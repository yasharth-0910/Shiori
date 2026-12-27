# ruff: noqa: E501
"""Rules-only field extractor (Phase 4): heading cues, the value converters and
sentence ids. No model, no network. Not found is better than a wrong answer, so every
rule answers only when its wording is plain, and an answer that cannot be tied to its
cited sentences is dropped.

    found = extract(doc_type, sentences)   # {field: Extracted}; a missing key = not found

Every rule works on `text_norm` (normalize.py) and quotes `text_orig` through the offset
map, so `value_ja` is the original wording. A rule that finds two different answers in
one document answers nothing. Fields covered: notice_date, procurement_type, bid_bond,
performance_bond, tax_basis, unified_qualification, language_currency, wto_covered, and
(v4) award_method, spec_access, submission_modes, delivery_deadline, performance_period,
contracting_officer, and title and issuer_org (D-89), and (P-030) item_category, contact, and
pointers only for scope_summary and delivery_location. A pointer such as 仕様書のとおり is answered as see_other_document
(normalized {"ref": {...}}), the same way a label writes it.
"""

import re
from collections.abc import Callable, Iterator

from pydantic import BaseModel, ValidationError

from shiori_core.fields import BY_ID, SeeOtherRef, validate_normalized
from shiori_core.models import Sentence
from shiori_core.normalize import normalize
from shiori_core.value_normalize import find_dates, find_tax_basis


class Extracted(BaseModel):
    field: str
    value_ja: str  # the original wording, one line per sentence it spans
    normalized: dict
    citations: list[str]
    status: str = "present"  # or see_other_document, when normalized is {"ref": ...}
    # why a person should look (two_offices); the app shows Needs review
    review: str | None = None


Hit = tuple[dict, str, list[str]]  # normalized, value_ja, sentence ids


class Joined:
    """Consecutive sentences read as one text (a sentence can end mid-phrase, so a cue
    and its value may sit in two of them). `cut` gives the original wording of a span of
    the joined normalized text and the ids of the sentences it touches."""

    def __init__(self, sents: list[Sentence]) -> None:
        self.sents = sents
        self.text = "".join(s.text_norm for s in sents)
        self.starts = [0]
        for s in sents:
            self.starts.append(self.starts[-1] + len(s.text_norm))

    def cut(self, a: int, b: int) -> tuple[str, list[str]]:
        parts, ids = [], []
        for k, s in enumerate(self.sents):
            lo, hi = max(a, self.starts[k]), min(b, self.starts[k + 1])
            if lo < hi:
                m = s.norm_to_orig
                parts.append(
                    s.text_orig[m[lo - self.starts[k]] : m[hi - 1 - self.starts[k]] + 1]
                )
                ids.append(s.id)
        return "\n".join(parts), ids


def windows(ss: list[Sentence]) -> Iterator[tuple[int, Joined, int]]:
    """(index, this sentence and the next read as one text, length of the first): a
    match that starts in the first part is reported once."""
    for i, s in enumerate(ss):
        yield i, Joined(ss[i : i + 2]), len(s.text_norm)


def one(hits: list[Hit]) -> Hit | None:
    """The first hit when every hit says the same, else nothing."""
    if hits and all(h[0] == hits[0][0] for h in hits):
        return hits[0]
    return None


# --- notice_date -------------------------------------------------------------------------

# Who signs a national notice. The notice date is the line of its own just above.
OFFICER = re.compile(r"支出負担行為担当官|契約担当官|契約責任者")


# A local body's head signs the notice on page 1 (旭川市長 今津寛介, 和歌山県知事 宮﨑 泉): the body
# name, the post, and a short person name (none, or up to 8 characters in 1-3 tokens). A line that
# goes on (旭川市長は、...) or addresses someone (殿, 宛) is not a signature.
_SIGN_CJK = r"[ぁ-ヿ一-鿿々]"
_SIGN_NAME = rf"(?:\s*[ァ-ヿ一-鿿々]{_SIGN_CJK}{{0,5}}(?:\s*{_SIGN_CJK}{{1,6}}){{0,2}})?"  # a name starts with a kanji or katakana, never a particle (が, に, は...)
_SIGN_BODY = r"[^\s\u3000（()、。0-9]{1,9}?"
_PREF_SIGN = re.compile(rf"(?P<body>{_SIGN_BODY}[都道府県])知事(?P<name>{_SIGN_NAME})")
_CITY_SIGN = re.compile(rf"(?P<body>{_SIGN_BODY}[市区町村])長(?P<name>{_SIGN_NAME})")
_ANY_POST_SIGN = re.compile(
    rf"[^\s\u3000（()、。0-9]{{2,16}}?(?:知事|長)(?P<name>{_SIGN_NAME})"
)
SIGN_ZONE = 12  # a page-1 signature block sits in the first sentences of the document


def _local_sign(t: str) -> re.Match[str] | None:
    """The 〇〇県知事 / 〇〇市長 ... signature line (whole sentence), else None."""
    t = t.strip()
    for pat in (_PREF_SIGN, _CITY_SIGN):
        m = pat.fullmatch(t)
        if m and not re.search(r"副|知事|又は", m["body"]) and not re.search(r"[殿宛様]", m["name"]) and len(re.sub(r"\s", "", m["name"])) <= 8:  # fmt: skip
            return m
    return None


def _any_post_sign(t: str) -> bool:
    """For the date only: any post line with a name (所長, 校長, ... 長) as the signature."""
    m = _ANY_POST_SIGN.fullmatch(t.strip())
    return bool(m and m["name"].strip() and not re.search(r"[殿宛様]", m["name"]) and len(re.sub(r"\s", "", m["name"])) <= 8)  # fmt: skip


def _date_only(t: str) -> bool:
    ds = find_dates(t.strip())
    return len(ds) == 1 and ds[0].value is not None and not ds[0].warning and ds[0].text == t.strip()  # fmt: skip


def notice_date(ss: list[Sentence]) -> Hit | None:
    """A sentence that is a date and nothing else, with an officer's title in one of the
    next three sentences (guide: "before the officer's name"). A portal date under its
    own label (公開開始日 and the like) has a short label sentence above it: not it."""
    hits: list[Hit] = []
    for i, s in enumerate(ss):
        t = s.text_norm.strip()
        ds = find_dates(t)
        if len(ds) != 1 or ds[0].value is None or ds[0].warning or ds[0].text != t:
            continue
        before = ss[i - 1].text_norm.strip() if i else ""
        if len(before) <= 12 and re.search(r"[日時間限]$", before):
            continue
        signed = (
            s.page == 1
            and i < SIGN_ZONE
            and i + 1 < len(ss)
            and (
                _local_sign(ss[i + 1].text_norm) or _any_post_sign(ss[i + 1].text_norm)
            )
        )  # the date line right above a page-1 signature
        if signed or any(OFFICER.search(x.text_norm) for x in ss[i + 1 : i + 4]):
            hits.append(
                ({"date": ds[0].value.isoformat()}, s.text_orig.strip(), [s.id])
            )
    return one(hits)


# --- procurement_type --------------------------------------------------------------------

TYPES = [
    ("open_competitive", re.compile(r"一般競争入札(?:に付|の入札公告|公告|を実施|により)")),
    ("designated_competitive", re.compile(r"指名競争入札(?:に付|の入札公告|公告|を実施|により|通知)")),
    ("proposal_competition", re.compile(r"公募型プロポーザル|プロポーザル方式|企画競争(?:に|を|の|により)")),
    ("open_counter", re.compile(r"オープンカウンター方式")),
]  # fmt: skip


def procurement_type(ss: list[Sentence]) -> Hit | None:
    """One type named in the document, by its plain wording (一般競争入札に付します,
    公募型プロポーザル, ...). Two different types: nothing. 公募 alone and 随意契約 have too
    many other uses to answer from."""
    hits: list[tuple[str, Hit]] = []
    for s in ss:
        for name, pat in TYPES:
            if m := pat.search(s.text_norm):
                j = Joined([s])
                q, ids = j.cut(m.start(), m.end())
                hits.append((name, ({"type": name}, q, ids)))
    if len({n for n, _ in hits}) != 1:
        return None
    # A statement (ends with 。) beats a title line that only names the procedure.
    return next((h for _, h in hits if h[1] and sentence_ends(h[2][0], ss)), hits[0][1])


def sentence_ends(sid: str, ss: list[Sentence]) -> bool:
    return any(s.id == sid and s.text_orig.rstrip().endswith("。") for s in ss)


# --- bid_bond, performance_bond ----------------------------------------------------------

_TAIL = re.compile(r"^(?:(?:及び|並びに|又は|、|・)(?:契約|入札)保証金|の?納付|の?額|について|に関する(?:事項|こと)|[\s:：\-ー・（）()])*")  # fmt: skip
# 免除 or 全額免除, alone or after the law article that allows it (P-036: 全額免除 in 人事院, 公正取引委員会,
# サイバー通信情報監理委員会, デジタル庁; 予算決算及び会計令第77条…により全額免除する in 財務省 and 郡山市).
_WAIVED = re.compile(
    r"^(?:[^。]{0,60}?第[0-9]+条[^。]{0,40}?により、?)?(?:全額)?免除(?:す?る|とする|します)?[。.]?$"
)
_RATE = re.compile(r"100分の(\d+(?:\.\d+)?)|(\d+(?:\.\d+)?)\s*(?:%|パーセント)")


def bond(ss: list[Sentence], cue: str) -> Hit | None:
    """`入札保証金及び契約保証金　免除` (the value in the same sentence or alone in a
    short one below) is waived; a percentage of the price to be paid in (契約金額の100分
    の10以上を契約保証金として納付) is required with that rate. Anything with a
    condition (ただし, 場合) says neither."""
    hits: list[Hit] = []
    for i, s in enumerate(ss):
        t = s.text_norm
        for m in re.finditer(cue, t):
            rest = t[m.end() :][_TAIL.match(t[m.end() :]).end() :]  # type: ignore[union-attr]
            end, nxt = len(t), ss[i + 1 : i + 2]
            if (
                not rest.strip(" 　。.:：")
                and nxt
                and _WAIVED.match(nxt[0].text_norm.strip())
            ):
                rest, end = nxt[0].text_norm, len(t) + len(nxt[0].text_norm)
            if _WAIVED.match(rest.strip()):
                q, ids = Joined([s, *nxt]).cut(m.start(), end)
                hits.append(({"status": "waived", "rate_percent": None}, q, ids))
                continue
            rates = {a or b for a, b in _RATE.findall(t)}
            if len(rates) == 1 and "免除" not in t and re.search(r"以上|納付|相当", t):
                q, ids = Joined([s]).cut(0, len(t))
                hits.append(
                    ({"status": "required", "rate_percent": float(rates.pop())}, q, ids)
                )
    return one(hits)


def bid_bond(ss: list[Sentence]) -> Hit | None:
    return bond(ss, "入札保証金")


def performance_bond(ss: list[Sentence]) -> Hit | None:
    return bond(ss, "契約保証金")


# --- tax_basis ---------------------------------------------------------------------------

BASIS = {"tax_included": "bid_includes_tax", "tax_excluded": "bid_excludes_tax"}


def tax_basis(ss: list[Sentence]) -> Hit | None:
    """The converter's tax wording (NUM-6): the award clause that adds 10% to the bid,
    消費税を含む and so on. Two readings in one document: nothing."""
    hits: list[Hit] = []
    for _, j, n in windows(ss):
        for f in find_tax_basis(j.text):
            if f.start < n:
                q, ids = j.cut(f.start, f.end)
                hits.append(({"basis": BASIS[str(f.value)]}, q, ids))
    return one(hits)


# --- unified_qualification ---------------------------------------------------------------

_UQ = re.compile(r"全省庁統一資格\)?")
_CATEGORY = re.compile(
    r"[^「」。]{0,8}?(「[^「」]+」(?:(?:、|又は|若しくは|及び)「[^「」]+」)*)"
)
_GRADES = re.compile(r"((?:「?[A-D]」?(?:、|・|又は|若しくは|及び)?)+)の?等級")
# P-046 (D-149): `等級に格付けされ、関東・甲信越地域の競争参加資格` (こども家庭庁, 人事院, 公正取引委員会,
# 財務省 on the main train documents): the region as written, without 地域, as the labels have it.
_REGION = re.compile(r"^に?格付けされ(?:た)?[、,]?\s*([^、。「」\s]{2,15}?)地域")


def unified_qualification(ss: list[Sentence]) -> Hit | None:
    """`全省庁統一資格「役務の提供等」においてＡ又はＢの等級`: the business category in
    corner brackets, then the grades. Both must be there. A region right after the grade
    (格付けされ、関東・甲信越地域の) is read too; any other region wording is left out."""
    hits: list[Hit] = []
    for _, j, n in windows(ss):
        for m in _UQ.finditer(j.text):
            if m.start() >= n:
                continue
            rest = j.text[m.end() :]
            c = _CATEGORY.match(rest)
            g = _GRADES.search(rest, c.end(), c.end() + 60) if c else None
            if c and g:
                grades = sorted(set(re.findall("[A-D]", g.group(1))))
                r = _REGION.match(rest[g.end() :])
                end = m.end() + g.end() + (r.end() if r else 0)
                q, ids = j.cut(m.start(), end)
                region = r.group(1) if r else None
                hits.append(
                    (
                        {"grades": grades, "category": c.group(1), "region": region},
                        q,
                        ids,
                    )
                )
    return one(hits)


# --- language_currency -------------------------------------------------------------------

_LANG = re.compile(
    r"日本語(?:及び|と)日本(?:国通貨|円)|言語は日本語[^。]{0,10}通貨は日本(?:国通貨|円)"
)


def language_currency(ss: list[Sentence]) -> Hit | None:
    """Japanese and yen, said in one phrase (日本語及び日本国通貨). Nothing else is
    answered: a document that allows English gets no answer."""
    hits: list[Hit] = []
    for s in ss:
        if (m := _LANG.search(s.text_norm)) and not re.search(
            r"英語|外国", s.text_norm
        ):
            q, ids = Joined([s]).cut(m.start(), m.end())
            hits.append(({"language": "ja", "currency": "JPY"}, q, ids))
    return one(hits)


# --- wto_covered -------------------------------------------------------------------------

_WTO = re.compile(r"WTO対象(外)?")


def wto_covered(ss: list[Sentence]) -> Hit | None:
    """The portal's heading mark `（WTO対象）` or `（WTO対象外）`."""
    hits: list[Hit] = []
    for s in ss:
        if m := _WTO.search(s.text_norm):
            q, ids = Joined([s]).cut(m.start(), m.end())
            hits.append(({"covered": m.group(1) is None}, q, ids))
    return one(hits)


# --- v4: headed values, pointers ---------------------------------------------------------

_NUM = re.compile(r"^[\s(（]*(?:[0-9一二三四五六七八九十]{1,2}[)）.．、]?\s*)?")


def headed(ss: list[Sentence], heading: str) -> Iterator[tuple[str, str, list[str]]]:
    """(value in normalized text, value in the original wording, sentence ids) for every
    `(4) 履行期間　<value>` line, numbering allowed. When the heading stands alone in a
    short sentence, the value is the next sentence (both are cited)."""
    head = re.compile(heading)
    for i, s in enumerate(ss):
        t = s.text_norm
        n = _NUM.match(t)
        m = head.match(t, n.end()) if n else None
        if not m:
            continue
        rest = t[m.end() :].lstrip(" :：")
        if rest.strip():
            q, ids = Joined([s]).cut(len(t) - len(rest), len(t))
            yield rest.strip(), q.strip(), ids
        elif len(t) <= 20 and i + 1 < len(ss):
            nxt = ss[i + 1]
            yield nxt.text_norm.strip(), nxt.text_orig.strip(), [s.id, nxt.id]


_POINTER = re.compile(r"(?:別途|別紙)?「?(入札説明書|仕様書)」?(?:のとおり|による)。?")
_KIND = {"入札説明書": "bid_instructions", "仕様書": "spec"}


def pointer(value: str, orig: str) -> dict | None:
    """`仕様書のとおり。` / `入札説明書による。` and nothing else. Two documents named
    (入札説明書及び仕様書による) fit no single kind: nothing."""
    if m := _POINTER.fullmatch(value):
        return {"ref": {"kind": _KIND[m.group(1)], "text_ja": orig}}
    return None


# --- award_method ------------------------------------------------------------------------

# P-036 wordings, each seen in 2+ organizations: 総合評価(の)方式をもって / により (衆議院, 内閣府);
# 総合評価(点の計算)の方法によって得られた数値の最も高い者 (総務省, 環境省); 最低の価格をもって…落札者とする
# (財務省, 和歌山県, 新潟県), but not the fallback clause …他の者のうち最低の価格をもって…落札者とすることがある.
_BEST = re.compile(r"総合評価落札方式(?:をもって|による)|総合評価の方法をもって|総合評価の?方式(?:をもって|により)|総合評価[^。]{0,8}方法によって得られた数値の最も高い者")  # fmt: skip
# P-046 (D-149), main train documents: a scored proposal whose top total becomes the candidate,
# 合計が最も高い1者を契約予定者, 最も評価の高い者を契約候補者 (郡山市, 八王子市); best_value under Q32.
_BEST_SCORE = re.compile(r"最も(?:評価の)?高い[^。]{0,12}(?:者|事業者|提案者|参加者)を(?:契約候補者|契約予定者|受託候補者|受注候補者)")  # fmt: skip
_LOWEST = re.compile(r"最低価格をもって[^。]{0,20}落札者|最低の価格をもって[^。]{0,20}落札者とする(?!こと)")  # fmt: skip


def award_method(ss: list[Sentence]) -> Hit | None:
    """総合評価落札方式をもって行う is best_value, 最低価格をもって…落札者とする is
    lowest_price. 総合評価のための書類 alone says neither. Both in one document: nothing."""
    hits: list[Hit] = []
    for _, j, n in windows(ss):
        for pat, method in ((_BEST, "best_value"), (_BEST_SCORE, "best_value"), (_LOWEST, "lowest_price")):  # fmt: skip
            for m in pat.finditer(j.text):
                if m.start() < n:
                    q, ids = j.cut(m.start(), m.end())
                    hits.append(({"method": method}, q, ids))
    return one(hits)


# --- spec_access -------------------------------------------------------------------------

_PUBLIC = re.compile(r"(?:本公告の日から原則、?)?「?電子調達システム」?(?:にて|に)(?:公告日より)?(?:交付|掲載)する。?")  # fmt: skip
_COUNTER = re.compile(r"本公告の日から(?:上記\(\d\)の)?場所にて交付する。?")
# P-046 (D-149), main train documents: the bid instructions are fetched from the system or the
# portal, said in the 交付方法 line (復興庁, デジタル庁) or in a sentence of its own that starts
# with 入札説明書は (財務省, 人事院, デジタル庁): 「調達ポータル」を利用して取得, 電子調達システムからダウンロード.
_SYSTEM = r"電子調達|調達ポータル|GEPS"
_ON_SYSTEM = re.compile(
    rf"^(?!.*(?:場所|窓口)).*(?:{_SYSTEM}).*(?:において|に|にて)(?:交付|掲載)"
)
_FETCH = re.compile(rf"^[・●\s]*入札説明書は[、,]?[^。]*(?:{_SYSTEM})[^。]*(?:から|を利用して|により)[^。]*(?:ダウンロード|入手|取得)")  # fmt: skip


def spec_access(ss: list[Sentence]) -> Hit | None:
    """How the bid documents are handed out, from the 入札説明書の交付方法 line: on the
    electronic system or the portal (public) or at the place named above (at_counter), or
    from a `入札説明書は…からダウンロード` sentence (public). A line of that heading that says
    anything else answers nothing, and then so does the 仕様 pointer. Without either,
    `(3) 仕様等　入札説明書による。` is see_other_document."""
    given = list(headed(ss, r"(?:入札説明書|仕様書)の交付方法(?![、及並])"))
    modes = []
    for v, q, ids in given:
        public = _PUBLIC.fullmatch(v) or _ON_SYSTEM.search(v)
        mode = "public" if public else "at_counter" if _COUNTER.fullmatch(v) else None
        modes.append(({"mode": mode}, q, ids))
    if modes and not all(m[0]["mode"] for m in modes):
        return None
    for s in ss:
        if _FETCH.match(s.text_norm):
            q, ids = Joined([s]).cut(s.text_norm.index("入札説明書"), len(s.text_norm))
            modes.append(({"mode": "public"}, q.strip(), ids))
    if modes:
        return one(modes)
    return pointer_only(ss, r"(?:調達案件の)?仕\s*様等?(?!書)")


def pointer_only(ss: list[Sentence], heading: str) -> Hit | None:
    """The pointer after a heading (`(5) 履行場所 入札説明書による。`), else nothing."""
    return one([(p, q, ids) for v, q, ids in headed(ss, heading) if (p := pointer(v, q))])  # fmt: skip


# --- scope_summary, delivery_location: pointers only (P-030) -----------------------------
# Outside the 15 dev documents (D-96, train split, open): 調達件名の仕様等 78cbeb82, 仕様等 805667f3,
# 業務内容 10f4a05d; 履行場所 9cb7e0fb, 仕様書のとおり e9196a6d. A value under these headings is the
# model's job (scope is a summary, a place is free text); only the pointer is read here.


def scope_summary(ss: list[Sentence]) -> Hit | None:
    return pointer_only(
        ss, r"(?:調達(?:案件|件名)の)?(?:仕\s*様|特質)等?(?!書)|業務の?内容"
    )


def delivery_location(ss: list[Sentence]) -> Hit | None:
    return pointer_only(ss, r"(?:納入|履行|納品|借入)場所")


# --- item_category -----------------------------------------------------------------------

_CODES = re.compile(r"\d+(?:\s*[、,・]\s*\d+)*。?")


def item_category(ss: list[Sentence]) -> Hit | None:
    """`(1) 品目分類番号 71、27`, or the codes alone in the next sentence: the codes as
    written (digits). Anything else after the heading answers nothing. Outside dev:
    6444d13c (one code), 0107de41 (codes on the next line)."""
    hits = [({"codes": re.findall(r"\d+", v)}, q, ids) for v, q, ids in headed(ss, r"品目分類番号") if _CODES.fullmatch(v)]  # fmt: skip
    return one(hits)


# --- submission_modes --------------------------------------------------------------------

# P-046 (D-149), main train documents: 調達ポータル and the verbs を使用した, を利用する調達案件,
# 入札書を提出 (財務省, 公正取引委員会, 郡山市, サイバー通信情報監理委員会); 電子契約 next to 応札
# is still bidding (復興庁). 紙による入札書の提出も可, 紙による入札を認める (財務省, こども家庭庁).
# Bring or post in one phrase, either order, with または / もしくは / 、 / a bracket after 持参,
# and 持参の場合 (郡山市, 八王子市, こども家庭庁). 郵送( is 郵送（ after NFKC (the old cue never matched).
_E_CUE = re.compile(r"電子(?:調達システム|入札)|調達ポータル")
_E_VERB = re.compile(r"で行う|を利用して行う|を利用することができる|を利用した|を使用した|を利用する調達案件|入札書を提出|利用対象|対象調達案件|対象案件|方式対象|システムによるが|システムによる。")  # fmt: skip
_E_NOT = re.compile(r"により難い|によりがたい|交付|掲載")
_PAPER = re.compile(
    r"紙入札|紙による従来の応札|紙」?による入札(?:書等?の提出|を認める)"
)
_BRING_OR_POST = r"(?:直接)?持参(?:\([^)]*\))?(?:又は|または|もしくは|若しくは|、)\s*郵(?:送|便)|郵(?:送|便)(?:又は|または|もしくは|若しくは|、)\s*(?:直接)?(?:持参|持込)"  # fmt: skip
_P_CUE = re.compile(rf"直接持参する方法|持参の場合|{_BRING_OR_POST}")
_M_CUE = re.compile(rf"郵送による|郵送の場合|郵便により|郵便\(|郵送\(|{_BRING_OR_POST}")  # fmt: skip
_M_NOT = re.compile(r"交付|返信用|郵便番号")
_REFUSED = re.compile(r"受け付けない|認めない|認められない")
_EMAIL = re.compile(
    r"(?:郵送|持参|郵便)[^。]{0,6}(?:又は|若しくは|、)\s*(?:電子)?メール|メールにより提出"
)


def submission_modes(ss: list[Sentence]) -> Hit | None:
    """The bidding ways the notice names in plain words: the electronic system (電子調達
    システムで行う), paper bids or bringing the bid (紙入札, 持参), mail (郵送による).
    A way never named is left out, as the labels do it (guide, gold wave 1). A refusal
    of mail (郵送等による入札は受け付けない) sets mail_not_allowed. A mail or e-mail
    choice (郵送又はメール) is not told apart from the system: nothing."""
    found: dict[str, list[Sentence]] = {"electronic": [], "in_person": [], "mail": []}
    refused: list[Sentence] = []
    for s in ss:
        t = s.text_norm
        if _EMAIL.search(t):
            return None
        if _REFUSED.search(t) and re.search(r"郵送|郵便", t):
            refused.append(s)
            continue
        e_contract_only = "電子契約" in t and "応札" not in t
        if (
            _E_CUE.search(t)
            and _E_VERB.search(t)
            and not _E_NOT.search(t)
            and not e_contract_only
        ):
            found["electronic"].append(s)
        if (_P_CUE.search(t) or _PAPER.search(t)) and not re.search(
            r"を除き|を除く", t
        ):
            found["in_person"].append(s)
        if _M_CUE.search(t) and not _M_NOT.search(t):
            found["mail"].append(s)
    if refused:
        found["mail"] = []
    if not found["electronic"]:
        # A paper bid named only as the way out of the system (紙入札方式に代える) says
        # nothing about the other ways when the system itself was not read.
        found["in_person"] = [x for x in found["in_person"] if not _PAPER.search(x.text_norm)]  # fmt: skip
    cited = sorted(
        {s.id: s for v in [*found.values(), refused] for s in v}.values(), key=ss.index
    )
    if not cited:
        return None
    modes = [k for k in ("in_person", "mail", "electronic") if found[k]]
    return (
        {"modes": modes, "mail_not_allowed": bool(refused)},
        "\n".join(s.text_orig.strip() for s in cited),
        [s.id for s in cited],
    )


# --- performance_period, delivery_deadline -----------------------------------------------

_PERIOD_HEAD = r"(?:履行期間|履行期限|契約期間|借入期間|業務期間|業務の期間|委託期間|賃貸借期間|事業の実施期間)"
# The start as a phrase: 契約締結日から, 契約の日から, 契約締結(請書提出)日から, 契約締結日の翌日~
_FROM = re.compile(r"(契約(?:締結)?(?:\([^)]*\))?(?:の日|日)?(?:の翌日)?)(?:から|~)\s*")


def _one_date(v: str):
    ds = find_dates(v)
    ok = len(ds) == 1 and ds[0].value is not None and not ds[0].warning
    return ds[0] if ok else None


def _two_dates(v: str) -> dict | None:
    """`令和８年４月１日から令和９年３月３１日(まで)`: a start date and an end date, nothing else."""
    ds = find_dates(v)
    if len(ds) != 2 or any(d.value is None or d.warning for d in ds):
        return None
    a, b = ds
    if v[: a.start].strip() or not re.fullmatch(r"\s*(?:から|~)\s*", v[a.end : b.start]) or not re.fullmatch(r"(?:まで)?。?", v[b.end :]):  # fmt: skip
        return None
    va, vb = a.value, b.value
    assert va is not None and vb is not None  # checked above
    return {"start": va.isoformat(), "end": vb.isoformat(), "relative_text": None}


def performance_period(
    ss: list[Sentence], head: str = _PERIOD_HEAD, proviso: bool = False
) -> Hit | None:
    """After a 履行期間, 契約期間, 業務期間 or 履行期限 heading: a pointer, or
    `契約締結日から令和９年２月２６日まで` (relative_text 契約締結日, end the date), or
    `最長 令和9年9月末まで` (the whole phrase in relative_text, guide). The date must stand
    whole in one sentence: a date the segmenter cut in two is not read. `proviso` (spec
    documents, D-93): a ただし clause after the period is cut off and never quoted."""
    hits: list[Hit] = []
    parsed: set[str] = set()  # heading words that gave a period
    unread: set[str] = set()  # heading words whose value is not a period we can read
    by = {x.id: x for x in ss}
    for v, q, ids in headed(ss, head):
        word = m.group() if (m := re.search(head, by[ids[0]].text_norm)) else ""
        if proviso and "ただし" in v:
            v, q = v.split("ただし")[0].strip(), q.split("ただし")[0].strip()
        hit = _period_hit(v, q, ids)
        if hit:
            hits.append(hit)
            parsed.add(word)
        elif find_dates(
            v
        ):  # dates we cannot read as a period; a line without a date is only prose
            unread.add(word)
    # A document that gives two periods under different words (契約期間 and 履行期間) and states one we
    # cannot read is ambiguous: the answer would be the other word's period, maybe not the one asked.
    if unread - parsed:
        return None
    return one(hits) or _same_end(hits)


def _same_end(hits: list[Hit]) -> Hit | None:
    """Several readings with the same end date, one of them only `契約締結の日から` and the others
    giving the start: the one with a start date, when all of those agree."""
    ends = {h[0].get("end") for h in hits}
    if len(ends) != 1 or None in ends:
        return None
    dated = [h for h in hits if h[0].get("start")]
    return one(dated) if dated and len(dated) < len(hits) else None


def _period_hit(v: str, q: str, ids: list[str]) -> Hit | None:
    if p := pointer(v, q):
        return p, q, ids
    if (two := _two_dates(v)) is not None:
        return two, q, ids
    if d := _one_date(v):
        pre, post = v[: d.start], v[d.end :]
        if (m := _FROM.fullmatch(pre)) and re.fullmatch(r"(?:まで)?。?", post):
            rel = m.group(1)
        elif re.fullmatch(r"最長\s*", pre) and re.fullmatch(r"まで。?", post):
            rel = v.rstrip("。")
        else:
            return None
        end = d.value.isoformat()  # type: ignore[union-attr]
        return {"start": None, "end": end, "relative_text": rel}, q, ids
    return None


def performance_period_spec(ss: list[Sentence]) -> Hit | None:
    """Spec documents (D-93): a ただし clause after the period is cut off."""
    return performance_period(ss, _PERIOD_HEAD, proviso=True)


def delivery_deadline(ss: list[Sentence]) -> Hit | None:
    """A 納入期限 line (goods): a date alone (`令和９年３月３０日(火)とする`) or a pointer
    (`別途仕様書のとおり`). 履行期限 is not read here: on a services notice the label is
    absent, and the wording does not tell goods from services."""
    hits: list[Hit] = []
    for v, q, ids in headed(ss, r"(?:機器)?納入期限(?:については)?"):
        if p := pointer(v, q):
            hits.append((p, q, ids))
        elif (d := _one_date(v)) and not v[: d.start].strip() and re.fullmatch(r"(?:まで)?(?:とする|です)?。?", v[d.end :]):  # fmt: skip
            hits.append(({"date": d.value.isoformat()}, q, ids))  # type: ignore[union-attr]
    return one(hits)


# --- contracting_officer -----------------------------------------------------------------

_OFFICER_LINE = re.compile(r"(支出負担行為担当官|契約担当官)")
_POST = re.compile(r".*[長官）)]$")
_NAME = re.compile(r"[぀-ヿ一-鿿々]{1,6}(?:\s+[぀-ヿ一-鿿々]{1,4})?")


def contracting_officer(ss: list[Sentence]) -> Hit | None:
    """The officer's title alone in a sentence, then the post and the name: in one
    sentence (`出入国在留管理庁次長　内藤惣一郎`) or the post in the next and the name
    in the one after (`総務省政策統括官（…）` / `阪本　克彦`). Anything else (a post with
    no name, page text stuck to it) answers nothing."""
    hits: list[Hit] = []
    for i, s in enumerate(ss):
        m = _OFFICER_LINE.fullmatch(s.text_norm.strip())
        if not m or i + 1 >= len(ss):
            continue
        a = ss[i + 1]
        tok = a.text_orig.split()
        if len(tok) == 2 or (len(tok) == 3 and all(len(x) <= 4 for x in tok[1:])):
            post, name, used = tok[0], " ".join(tok[1:]), [s, a]
        elif len(tok) == 1 and i + 2 < len(ss) and (b := ss[i + 2]) and _NAME.fullmatch(b.text_orig.strip()):  # fmt: skip
            post, name, used = tok[0], " ".join(b.text_orig.split()), [s, a, b]
        else:
            continue
        if not _POST.match(normalize(post)[0]):
            continue
        hits.append(
            (
                {"title": f"{m.group(1)} {post}", "name": name},
                "\n".join(x.text_orig.strip() for x in used),
                [x.id for x in used],
            )
        )
    return one(hits) if hits else one(_head_signer(ss))


def _head_signer(ss: list[Sentence]) -> list[Hit]:
    """A local notice with no officer line is signed by the head of the body on page 1
    (和歌山県知事 宮﨑 泉, 旭川市長 ...; P-036: 郡山市, 奈良市, 旭川市, 金沢市, 和歌山県): title is the
    post (和歌山県知事), name the person. The same signature line as issuer_org, on the same
    condition: a name, or a lone date line above it. A name the PDF spaced out letter by
    letter is joined up; otherwise its spaces become one."""
    hits: list[Hit] = []
    for i, s in enumerate(ss[:SIGN_ZONE]):
        m = _local_sign(s.text_norm) if s.page == 1 else None
        if not m or not (m["name"].strip() or (i and _date_only(ss[i - 1].text_norm))):
            continue
        off = len(s.text_norm) - len(s.text_norm.lstrip())
        j = Joined([s])
        post = j.cut(off + m.start("body"), off + m.start("name"))[0].strip()
        tok = j.cut(off + m.start("name"), off + m.end("name"))[0].split()
        name = ("" if all(len(x) == 1 for x in tok) else " ").join(tok) or None
        hits.append(({"title": post, "name": name}, s.text_orig.strip(), [s.id]))
    return hits


def agreed(hits: list[Hit]) -> Hit | None:
    """A text field's answer when every hit says the same text (spaces and a trailing quantity such as 一式
    ignored): the longest wording, citing every sentence any hit used. A hit that is only the
    start of another (a line wrap cut it: 農林水産統計システ) agrees with it. Different
    texts: nothing."""

    def key(h: Hit) -> str:
        return re.sub(r"[0-9一]+(?:式|台)$", "", _strip(normalize(h[1])[0]))

    if not hits:
        return None
    best = max(hits, key=lambda h: len(key(h)))
    if not all(key(best).startswith(key(h)) for h in hits):
        return None
    ids = list(dict.fromkeys(i for h in hits for i in h[2]))
    return {}, best[1], ids


# --- title -------------------------------------------------------------------------------

# Labels in front of the title, as the dev scan found them (data/cache/rules_title_issuer_scan.txt):
# the portal header 調達案件名称, 案件名, (n) 購入等/借入等件名及び数量, (1) 件名, and in spec and
# bid-instruction documents 業務名, 委託業務名, 調達業務の名称. A label must end there: 調達件名の特質等
# is a different line. The value may follow the label with no space or colon (（１）委託業務名わかやま…,
# 53320d90) unless a connector, particle or bracket follows it (件名及び, 件名の, 業務名称, 件名（…）). 契約件名 (the cover sheet of a notice) is not listed: it can disagree with the notice.
_TITLE_LABEL = r"(?:調達案件名称|案件名|(?:購入等|借入等|賃借等|調達|公募)?件名(?:及び数量)?|件\s{1,3}名|(?:委託)?業務名|調達業務の名称)(?=\s|[:：]|$|(?![及並又等のはがをにでと称欄、・，,（(]))"
_QTY = re.compile(
    r"[\s\u3000]+[0-9０-９一二三四五六七八九十]+(?:式|台)(?:[（(][^）)]*[）)])?$"
)  # "<title>　一式", "<title> ２式（電子入札対象案件）" after 件名及び数量: the quantity, not the name
_DEFINED = re.compile(
    r"[（(]以下[^）)]*[）)]$"
)  # "（以下「本整備業務」という。）" after a name
_DEFINED_MID = re.compile(
    r"[（(]以下[^）)]*[）)]"
)  # a definition left after the trailing one is cut
_CASE_NO = re.compile(
    r"^[0-9０-９]{2}-[0-9０-９]{3,}"
)  # a portal case number in front of the name: where the name ends is unclear
_NUMBERED = re.compile(r"^[(（]?[0-9一二三四五六七八九十]{1,2}[)）.．、]")
_LEADER = re.compile(
    r"[.．…‥・]{4,}"
)  # a table-of-contents line: label, leader dots, page number


# Table column labels that can follow an empty 件名 cell (a list page: 件名 / 契約種別 / 開札日 ...).
_COLUMN_LABELS = re.compile(
    r"(?:No\.?)?(?:契約種別|契約番号|契約方法|契約区分|営業種目(?:・取扱品目)?|取扱品目|開札日|開札場所|備考|申込期限|公告日|公告番号|"
    r"担当課|担当部署|担当者|納入場所|履行場所|履行期間|履行期限|入札方法|入札日|予定価格|区分|種別|種目|品名|摘要|数量|単位|規格|業務内容|業務の内容)等?"
)


_COLUMN_RUN = re.compile(
    f"(?:{_COLUMN_LABELS.pattern})+"
)  # a glued label has no space to split a run of them


def _title_ok(v: str) -> bool:
    """A title is a name: not a numbered heading that follows an empty label, not a label, not a
    table column label, not several project names run together (a （以下「…」という。） in the
    middle of the text: each project defines its own short name)."""
    v = re.sub(r"\s+", "", v)
    return (
        len(v) >= 4
        and not _NUMBERED.match(v)
        and not _LEADER.search(v)
        and not _CASE_NO.match(v)
        and not re.fullmatch(_TITLE_LABEL, v)
        and not _COLUMN_RUN.fullmatch(v)
        and not _DEFINED_MID.search(_DEFINED.sub("", v))
    )


# Spec documents (D-93): the cover line `１．業務の名称<name>` has no space after the label, and
# `１ 業務の名称` / next line is the name. The label must not be followed by a connector (業務の名称及び...).
_SPEC_TITLE_LABEL = rf"(?:{_TITLE_LABEL}|業務の名称(?![及並又等のは、・]))"


# P-046 (D-149): a national notice's `１　競争入札に付する事項` heading alone on its line, then the
# name with no label of its own (人事院, 財務省 on the main train documents). A numbered next line
# (（１）件名 …) is not a name; that line answers through its own label.
_BODY_TITLE_HEAD = r"競争入札に付する事項$"


def title(ss: list[Sentence], label: str = _TITLE_LABEL) -> Hit | None:
    """The text after a title label (same line, or the next sentence when the label stands
    alone). Every label in the document must give the same text (spaces ignored); two
    different titles, such as a cover sheet and the notice itself, answer nothing."""
    hits: list[Hit] = []
    by = {s.id: s for s in ss}
    for norm_v, orig_v, ids in [*headed(ss, label), *headed(ss, _BODY_TITLE_HEAD)]:
        if "及び数量" in by[ids[0]].text_norm and (m := _QTY.search(orig_v)):
            orig_v, norm_v = orig_v[: m.start()], _QTY.sub("", norm_v)
        if m := _DEFINED.search(orig_v):
            orig_v, norm_v = orig_v[: m.start()], _DEFINED.sub("", norm_v)
        if _title_ok(norm_v.strip()):
            hits.append(({}, orig_v.strip(), ids))
    return agreed(hits)


# --- issuer_org --------------------------------------------------------------------------

_ORG_END = r"(?:省|庁|府|院|委員会|県|都|道|市|区|町|村|機構)"
_ORG_LINE = re.compile(rf"\S{{2,20}}{_ORG_END}")
_ORG_PREFIX = re.compile(
    r"[^\s\u3000（(、。]{1,14}?(?:省|庁|府|院|委員会)"
)  # 院, 委員会: P-046 (人事院, 公正取引委員会)
_ADDRESSED = re.compile(
    r"(?:殿|宛|様)$"
)  # a form addressed to the officer, not the signature


def issuer_org(ss: list[Sentence]) -> Hit | None:
    """The body that issues the notice, from two places a national notice states it: the
    portal line under 調達機関, a bare name (省, 庁, 府, ...); or the line under the officer's
    title (支出負担行為担当官), where the name is the start of the post: 法務省大臣官房会計課長
    -> 法務省 (up to the first 省, 庁 or 府). A post that does not start with one of those
    names (気象衛星センター所長) answers nothing. Different names in one document: nothing."""
    hits: list[Hit] = []
    for norm_v, orig_v, ids in headed(ss, r"調達機関(?![番所])"):
        if len(ids) == 2 and _ORG_LINE.fullmatch(norm_v.strip()):
            hits.append(({}, orig_v.strip(), ids[1:]))
    for i, s in enumerate(
        ss[:SIGN_ZONE]
    ):  # the page-1 signature of a prefecture, city, town or village
        m = _local_sign(s.text_norm) if s.page == 1 else None
        if m and (m["name"].strip() or (i and _date_only(ss[i - 1].text_norm))):
            t = s.text_norm
            off = len(t) - len(t.lstrip()) + m.start("body")
            q, ids = Joined([s]).cut(off, off + len(m["body"]))
            hits.append(({}, q.strip(), ids))
    for i, s in enumerate(ss[:-1]):
        if re.fullmatch(OFFICER.pattern, s.text_norm.strip()) and not _ADDRESSED.search(ss[i + 1].text_norm.strip()) and (m := _ORG_PREFIX.match(ss[i + 1].text_norm.strip())):  # fmt: skip
            nxt = ss[i + 1]
            off = len(nxt.text_norm) - len(nxt.text_norm.lstrip())
            q, ids = Joined([nxt]).cut(off + m.start(), off + m.end())
            hits.append(({}, q.strip(), ids))
    hits += _dept_org(ss)
    return agreed(hits)


# A local notice names the issuing body in the line under its department heading (契約担当部局,
# 業務担当部局, 調達業務を委託する部局の名称及び所在地): `旭川市経済部経済総務課` -> 旭川市. The body
# is the prefecture or city only (a unit below it is never the org, docs/labeling_guide.md).
_DEPT_HEAD = re.compile(
    r"^[\s(（第]*(?:[0-9０-９一二三四五六七八九十]{1,2}[)）.．、]?\s*)?"
    r"(?:(?:契約|業務)?担当部局|(?:調達業務を委託する)?部局の名称(?:及び所在地)?)$"
)
_NOT_NAME = r"[^\s\u3000（()、。0-9０-９〒]"
_DEPT_LINE = re.compile(
    rf"(?:[ア-オ]\s*)?(?P<org>北海道|東京都|(?:大阪|京都)府|{_NOT_NAME}{{1,4}}?県|{_NOT_NAME}{{1,5}}?市)"
    r"(?=\S*?(?:部|課|局|係|室|庁|センター))"
)  # ponytail: first 市 or 県 ends the name (四日市市 is cut to 四日市); a list of names if it matters


# A spec that names its client in the opening sentence: 本仕様書は、旭川市が受託事業者 ... / 旭川市(以下「甲」という。)が整備する.
# P-046 (D-149), main train documents: この要領は、郡山市が (郡山市), and a sentence that opens with the
# body and its defined short name, 八王子市（以下「本市」という。） (八王子市); 10 of 10 agree with the labels.
_LOCAL_BODY = (
    rf"北海道|東京都|(?:大阪|京都)府|{_NOT_NAME}{{1,4}}?県|{_NOT_NAME}{{1,5}}?市"
)
_SPEC_CLIENT = re.compile(
    rf"(?:(?:本仕様書|この要領|本要領)は[、,]\s*(?P<org>{_LOCAL_BODY})(?=が|[(（]以下)|(?P<org2>{_LOCAL_BODY})[(（]以下[「『])"
)
# P-046 (D-149): a bid instruction or spec cover whose page 1 has a line that is the body's name
# alone (デジタル庁, 郡山市; 12 documents). A city's board (郡山市教育委員会) is the city.
_COVER_ORG = re.compile(
    rf"(?P<org>{_LOCAL_BODY})(?:{_NOT_NAME}{{1,8}}委員会)?|(?P<org2>{_NOT_NAME}{{1,10}}?(?:省|庁|府|院|委員会))"
)


def _org_at(s: Sentence, m: re.Match[str]) -> Hit:
    """The org group (org, or org2 when org did not take part) of a match on the stripped text."""
    g = "org" if m["org"] else "org2"
    t = s.text_norm
    off = len(t) - len(t.lstrip()) + m.start(g)
    q, ids = Joined([s]).cut(off, off + len(m[g]))
    return {}, q.strip(), ids


def _dept_org(ss: list[Sentence]) -> list[Hit]:
    hits: list[Hit] = []
    for s in ss:
        if m := _SPEC_CLIENT.match(s.text_norm.strip()):
            hits.append(_org_at(s, m))
    for s in [s for s in ss if s.page == 1][:SIGN_ZONE]:
        if m := _COVER_ORG.fullmatch(s.text_norm.strip()):
            hits.append(_org_at(s, m))
    for i, s in enumerate(ss):
        if not _DEPT_HEAD.match(s.text_norm.strip()):
            continue
        for nxt in ss[
            i + 1 : i + 5
        ]:  # skip a date, 〒 address or ア 名称 line in between
            t = nxt.text_norm
            m = _DEPT_LINE.match(t.strip())
            if m:
                off = len(t) - len(t.lstrip()) + m.start("org")
                q, ids = Joined([nxt]).cut(off, off + len(m["org"]))
                hits.append(
                    ({}, q.strip(), [s.id, *ids])
                )  # the heading too: the section parser misses a glued 第3契約担当部局
                break
    return hits


# --- contact -----------------------------------------------------------------------------
# A 問い合わせ先 / 連絡先 block: the heading, then the office, phone and e-mail in the lines
# under it, up to the next numbered item. Outside the 15 dev documents (D-96, train split, open):
# one sentence 28e4e612, separate lines 9cb7e0fb, org and unit split by spaces 72340455, two
# offices with a contract one 7bddb428, two offices with none c8448fb9.

# P-046 (D-149): 担当部局 / 担当部署 heads the office block too (郡山市, こども家庭庁, 八王子市 on
# the main train documents), and a heading may be numbered 第４.
_CONTACT_CUE = re.compile(
    r"(?:問い?合わ?せ先?|連\s*絡\s*先|担当部[局署])(?=\s|$|[:：等])"
)
_CONTACT_HEAD = re.compile(
    rf"^[\s(（]*(?:第?[0-9]{{1,2}}[)）.．、]?\s*)?[^。0-9〒:：]{{0,60}}?{_CONTACT_CUE.pattern}"
)
_ITEM_START = re.compile(
    r"^\s*(?:[(（][0-9]{1,2}[)）]|[0-9]{1,2}\s*[.．、]|[0-9]{1,2}\s)"
)
_BLOCK = 8  # lines read under a contact heading, at most
_LOCAL_ORG = r"北海道|東京都|(?:大阪|京都)府|[^\s]{2,4}?県|[^\s]{2,5}?市"
_NATIONAL_ORG = r"[^\s]{1,10}?(?:省|庁|府|院|委員会)"
_ORG = re.compile(rf"(?:{_LOCAL_ORG})|(?:{_NATIONAL_ORG})")
_OFFICE_END = re.compile(
    r"(?:課|係|室|局|班|部|官|センター|グループ|チーム|事務所|担当|G)$"
)
_ADDRESS = re.compile(r"〒|\d+(?:-\d+)+|\d+番|\d+号|\d+階|丁目|番地")
# where a unit name ends: a person's tag, the phone, the fax, the e-mail
_TOKEN_CUT = re.compile(r"\(担当|電\s*話|TEL|Tel|tel|FAX|内線|E-?mail|メール")
_PHONE = re.compile(r"(?:電\s*話(?:番号)?|TEL|Tel|tel|連\s*絡\s*先)\s*[:：]?\s*(?:電話)?\s*(0\d{1,4}-\d{1,4}-\d{3,4})")  # fmt: skip
_MAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")
_CONTRACT = re.compile(r"契約|入札|手続")


def _office_tokens(j: Joined, start: int) -> list[tuple[int, int, str]]:
    """(start, end, kind) of every token from `start` on that can be part of an office
    name: an org name alone ("org", 農林水産省) or a unit ("unit", 総務課会計係). A sentence
    end splits tokens too, but a wrapped line still runs on: 農林水産省 / 大臣官房... ."""
    out = []
    for k in range(len(j.sents)):
        lo = max(start, j.starts[k])
        t = j.text[lo : j.starts[k + 1]]
        if k > 0 and (m := _CONTACT_HEAD.match(t)):  # a sub-heading: what follows it
            lo, t = lo + m.end(), t[m.end() :]
        for tm in re.finditer(r"\S+", t):
            tok = tm.group()
            a = lo + tm.start()
            if lab := re.match(r"[^:：]{0,12}[:：]\s*", tok):  # 住所:, 担当:, 連絡先:
                tok, a = tok[lab.end() :], a + lab.end()
            if c := _TOKEN_CUT.search(tok):
                tok = tok[: c.start()]
            if bullet := re.match(r"[・●○■◆※①-⑳]+", tok):
                tok, a = tok[bullet.end() :], a + bullet.end()
            if not tok or _ADDRESS.search(tok):
                out.append((a, a, "other"))
            elif _ORG.fullmatch(tok):
                out.append((a, a + len(tok), "org"))
            # not 担当 alone, a surname such as 阿部, or a label such as 入札手続関係
            elif _OFFICE_END.search(tok) and len(tok) >= 3 and not tok.endswith("関係"):
                out.append((a, a + len(tok), "unit"))
            else:
                out.append((a, a + len(tok), "other"))
    return out


def _offices(j: Joined, start: int) -> list[tuple[int, int]]:
    """(start, end) in the block's text of each run of org and unit tokens that holds a unit."""
    runs: list[list[tuple[int, int, str]]] = [[]]
    for tok in _office_tokens(j, start):
        if tok[2] == "other":
            runs.append([])
        else:
            runs[-1].append(tok)
    return [(r[0][0], r[-1][1]) for r in runs if any(k == "unit" for *_, k in r)]


def _one_of(pat: re.Pattern[str], text: str, group: int = 0) -> re.Match[str] | None:
    """The match when every match in `text` says the same, else None."""
    ms = list(pat.finditer(text))
    return ms[0] if ms and len({m.group(group) for m in ms}) == 1 else None


def _office_hit(ss: list[Sentence], i: int, j: Joined, a: int, b: int, end: int) -> Hit:
    """The office at j.text[a:b] split into org and department, with the one phone and the
    one e-mail written between it and `end` (several different ones: none). value_ja keeps
    the original wording; phone and e-mail are the same characters with the width folded."""
    office, ids = j.cut(a, b)
    office = office.replace("\n", "")  # a wrapped line: 農林水産省 / 大臣官房...
    org = m.group() if (m := _ORG.match(office)) else None
    dept = office[len(org) :].strip() if org else office
    lines, cited = [office], [ss[i].id, *ids]
    found: dict[str, str | None] = {"phone": None, "email": None}
    for key, pat, g in (("phone", _PHONE, 1), ("email", _MAIL, 0)):
        if m := _one_of(pat, j.text[b:end], g):
            q, qids = j.cut(b + m.start(g), b + m.end(g))
            found[key] = m.group(
                g
            )  # width folded only (０３－ is 03-), as the labeling guide writes it
            lines += q.split("\n")
            cited += qids
    normalized = {"org": org, "department": dept or None, **found}
    return normalized, "\n".join(lines), list(dict.fromkeys(cited))


def _contact_block(ss: list[Sentence], i: int) -> tuple[int, list[tuple[Hit, str]]]:
    """(index after the block, (contact, the text that introduces it) for each office) for
    the block whose heading is ss[i]. The heading introduces the office only when it is the
    block's one office: two offices share it."""
    block = [ss[i]]
    for s in ss[i + 1 : i + 1 + _BLOCK]:
        if _ITEM_START.match(s.text_norm) and not _CONTACT_HEAD.match(s.text_norm):
            break
        block.append(s)
    j = Joined(block)
    head = _CONTACT_HEAD.match(ss[i].text_norm)
    assert head  # the caller matched it
    offices = _offices(j, head.end())
    if not offices:
        return i + len(block), []
    starts = [0 if len(offices) == 1 else head.end()] + [b for _, b in offices[:-1]]
    ends = [a for a, _ in offices[1:]] + [len(j.text)]
    return i + len(block), [
        (_office_hit(ss, i, j, a, b, end), j.text[st:b])
        for (a, b), st, end in zip(offices, starts, ends, strict=True)
    ]


def _contact(ss: list[Sentence]) -> tuple[Hit | None, bool]:
    """The contact, and whether it was picked from two offices: the one whose own lines
    name the contract or the bid (契約, 入札, 手続), open question in decisions.md."""
    cands: list[tuple[Hit, str]] = []
    i = 0
    while i < len(ss):
        if _CONTACT_HEAD.match(ss[i].text_norm):
            # a sub-heading inside the block is not a new block
            i, found = _contact_block(ss, i)
            cands += found
        else:
            i += 1
    name = lambda h: _strip(f"{h[0]['org'] or ''}{h[0]['department'] or ''}")  # noqa: E731
    if len({name(h) for h, _ in cands}) > 1:
        said = [(h, c) for h, c in cands if _CONTRACT.search(c)]
        if len({name(h) for h, _ in said}) != 1:
            return None, False
        return one([h for h, _ in said]), True
    return one([h for h, _ in cands]), False


def contact(ss: list[Sentence]) -> Hit | None:
    """The office, phone and e-mail of the 問い合わせ先 / 連絡先 block: org (a 省, 庁, 府,
    院 or 委員会, or a prefecture or city) and department from the office line, phone and
    e-mail copied as written. A block that names two offices answers the one its own lines
    tie to the contract or the bid, marked for review; two such or none: nothing. Blocks
    that disagree: nothing."""
    return _contact(ss)[0]


def contact_review(ss: list[Sentence]) -> str | None:
    return "two_offices" if _contact(ss)[1] else None


# Fields whose answer can carry a reason to review it (Extracted.review).
REVIEW: dict[str, Callable[[list[Sentence]], str | None]] = {"contact": contact_review}


# --- the extractor -----------------------------------------------------------------------

RULES: dict[str, Callable[[list[Sentence]], Hit | None]] = {
    "notice_date": notice_date,
    "procurement_type": procurement_type,
    "bid_bond": bid_bond,
    "performance_bond": performance_bond,
    "tax_basis": tax_basis,
    "unified_qualification": unified_qualification,
    "language_currency": language_currency,
    "wto_covered": wto_covered,
    "award_method": award_method,
    "spec_access": spec_access,
    "submission_modes": submission_modes,
    "delivery_deadline": delivery_deadline,
    "performance_period": performance_period,
    "contracting_officer": contracting_officer,
    "title": title,
    "issuer_org": issuer_org,
    "item_category": item_category,
    "scope_summary": scope_summary,
    "delivery_location": delivery_location,
    "contact": contact,
}


def title_spec(ss: list[Sentence]) -> Hit | None:
    return title(ss, _SPEC_TITLE_LABEL)


# Rules that replace the general one for a document type; every other type is untouched.
SPEC_RULES: dict[str, Callable[[list[Sentence]], Hit | None]] = {
    "title": title_spec,
    "performance_period": performance_period_spec,
}


def _strip(s: str) -> str:
    return re.sub(r"\s+", "", s)


def value_in_citation(value_ja: str, cited: list[Sentence]) -> bool:
    """Every line of `value_ja`, normalized like the sentences, occurs in the cited
    sentences (spaces ignored), also across a join of them."""
    pools = [_strip(s.text_norm) for s in cited] + [
        "".join(_strip(s.text_norm) for s in cited)
    ]
    return all(_strip(normalize(p)[0]) in pool for p in value_ja.split("\n") if p for pool in pools[-1:])  # fmt: skip


def verified(field: str, hit: Hit, by_id: dict[str, Sentence]) -> Extracted | None:
    """The answer, or None when it cannot be tied to the sentences it cites."""
    normalized, value_ja, ids = hit
    cited = [by_id[i] for i in ids if i in by_id]
    if not ids or len(cited) != len(ids) or not value_ja.strip():
        return None
    if not value_in_citation(value_ja, cited):
        return None
    status = "present"
    try:
        if "ref" in normalized:
            status = "see_other_document"
            if set(normalized) != {"ref"}:
                return None
            SeeOtherRef.model_validate(normalized["ref"])
        else:
            validate_normalized(
                field, normalized or None
            )  # a text field has no normalized value: {}
    except ValidationError:
        return None
    return Extracted(
        field=field,
        value_ja=value_ja,
        normalized=normalized,
        citations=ids,
        status=status,
    )


def extract(doc_type: str, sentences: list[Sentence]) -> dict[str, Extracted]:
    """Every field the rules can answer for this document type. Japanese sentences only."""
    ss = [s for s in sentences if s.language == "ja"]
    by_id = {s.id: s for s in ss}
    out: dict[str, Extracted] = {}
    for field, rule in RULES.items():
        if doc_type not in BY_ID[field].applies_to:
            continue
        if doc_type == "spec":
            rule = SPEC_RULES.get(field, rule)
        if (hit := rule(ss)) and (ans := verified(field, hit, by_id)):
            if why := REVIEW.get(field):
                ans.review = why(ss)
            out[field] = ans
    return out
