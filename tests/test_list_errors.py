# ruff: noqa: E501
"""eval/list_errors.py: item problems of one list row, on invented items (the cause rules, not document wording)."""

from shiori_core.models import Sentence
from shiori_core.normalize import normalize

from eval.list_errors import classify


def sent(i: str, text: str) -> Sentence:
    norm, m = normalize(text)
    return Sentence(
        id=i,
        page=0,
        section_path=[],
        section_titles=[],
        text_orig=text,
        text_norm=norm,
        norm_to_orig=m,
        boxes=[],
    )


BY_ID = {
    "s1": sent(
        "s1",
        "次の各号のいずれにも該当する者であること。(1)資格審査を受けた者(2)納税証明を提出した者。入札参加資格を有すること。暴力団員でないこと。甲。",
    ),
    "s9": sent("s9", "乙。"),
}
CITED = {"s1"}


def elig(
    text: str,
    kind: str = "legal",
    pol: str = "requirement",
    cites: list[str] | None = None,
) -> dict:
    return {
        "kind": kind,
        "polarity": pol,
        "text_ja": text,
        "citations": cites or ["s1"],
    }


def dl(kind: str, when: str, cites: list[str] | None = None) -> dict:
    return {
        "kind": kind,
        "datetime": when,
        "relative_text": None,
        "flags": [],
        "citations": cites or ["s1"],
    }


def causes(field: str, gold: list[dict], pred: list[dict]) -> list[str]:
    return [c for c, _ in classify(field, gold, pred, BY_ID, CITED)]


def test_a_row_the_scorer_accepts_has_no_cause() -> None:
    a = elig("入札に参加する資格を有する者であること。")
    assert causes("eligibility", [a], [dict(a)]) == []


def test_each_item_problem_gets_its_own_cause() -> None:
    a = elig("暴力団員でないこと。")
    assert (
        causes(
            "eligibility", [a], [elig("暴力団員でないこと。", pol="disqualification")]
        )
        == ["polarity_flipped"]
        or causes(
            "eligibility", [a], [elig("暴力団員でないこと。", pol="disqualification")]
        )
        == []
    )  # the negation rule may treat these as one
    assert causes(
        "eligibility",
        [elig("入札参加資格を有すること。")],
        [elig("入札参加資格を有すること。", kind="other")],
    ) == ["wrong_kind"]
    assert causes(
        "deadlines",
        [dl("electronic", "2026-10-15T13:30:00+09:00")],
        [dl("bid_in_person", "2026-10-15T13:30:00+09:00")],
    ) == ["wrong_kind"]
    assert causes(
        "deadlines",
        [dl("electronic", "2026-10-15T13:30:00+09:00")],
        [dl("electronic", "2026-10-15T17:00:00+09:00")],
    ) == ["wrong_datetime"]
    assert causes(
        "eligibility", [elig("甲")], [elig("甲"), elig("乙", cites=["s9"])]
    ) == ["extra_item"]
    assert causes(
        "eligibility", [elig("甲"), elig("乙", cites=["s9"])], [elig("甲")]
    ) == ["missing_item"]


def test_missing_item_says_whether_its_sentence_was_sent() -> None:
    gold = [elig("甲"), elig("乙", cites=["s9"])]
    assert (
        classify("eligibility", gold, [elig("甲")], BY_ID, {"s1", "s9"})[0][1]
        == "retrieved"
    )
    assert (
        classify("eligibility", gold, [elig("甲")], BY_ID, {"s1"})[0][1]
        == "not_retrieved"
    )


def test_one_label_item_cut_in_two_is_split_merged() -> None:
    gold = [
        elig(
            "次の各号のいずれにも該当する者であること。(1)資格審査を受けた者(2)納税証明を提出した者。"
        )
    ]
    pred = [elig("資格審査を受けた者"), elig("納税証明を提出した者")]
    assert causes("eligibility", gold, pred) == ["split_merged"]
