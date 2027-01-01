import { collapsedLine, itemEn, valueFirst, type En, type Items } from "./fieldview.ts";
import { eventKey, type State } from "./status.ts";
import type { Field, Fixture, Item } from "./types";

// Summary lines are fixed templates filled with a Verified field's own stored values (D-77, D-80).
// The sidecar stores no English (value_en and text_en are null), so a value is what the Fields tab answers with
// (code-made English, or the translation once it has arrived), else the document's own Japanese (D-128). No free
// text. Order is the order of SLOTS. The state function is passed in so this file stays free of
// imports that node's test runner cannot resolve (see test/summary.test.ts).
export type Line = En & { key: string; sid: string; page: number }; // ja: the document's Japanese; mt: labelled on screen
export type Summary = { lines: Line[]; unused: { field: string; note: string | null }[] };

// A slot gives one line per list item (item), or, with no item template or no items, one line from the field's
// value (value). item returns null when the item has nothing to say, and then it gives no line. made is for a
// field whose answer scalarAnswer does not write.
type ItemLine = (i: Item, tr: Items | null) => En | null;
type Slot = { field: string; value?: (v: string) => string; made?: (f: Field) => string | null; item?: ItemLine };

const tidy = (s: string) => s.trim().replace(/[.。]+$/, "");
const asJa = (ja: string | null): En | null => (ja ? { text: ja, mt: false, ja: true } : null);
const text = (template: (v: string) => string): ItemLine => (i, tr) => {
  const a = itemEn(i, tr) ?? asJa(i.text_ja);
  return a && { ...a, text: template(tidy(a.text)) };
};

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

// "2026-10-16T17:00:00+09:00" -> "16 Oct 2026, 17:00"; a date-only value has no time. Read from the
// string as stored (Japan time); no Date object, so the machine's time zone cannot move it.
export function formatWhen(iso: string): string | null {
  const m = /^(\d{4})-(\d{2})-(\d{2})(?:T(\d{2}:\d{2}))?/.exec(iso);
  if (!m) return null;
  const date = `${Number(m[3])} ${MONTHS[Number(m[2]) - 1] ?? "?"} ${m[1]}`;
  return m[4] ? `${date}, ${m[4]}` : date;
}

// One template per deadline kind (field_schema.md). Bid kinds say how bids come in.
const BID_HOW: Record<string, string> = { bid_in_person: "in person", mail_arrival: "by mail", electronic: "electronic" };
const DEADLINE: Record<string, (when: string) => string> = {
  bid_in_person: (w) => `Bids due ${w} (${BID_HOW.bid_in_person}).`,
  mail_arrival: (w) => `Bids due ${w} (${BID_HOW.mail_arrival}).`,
  electronic: (w) => `Bids due ${w} (${BID_HOW.electronic}).`,
  bid_opening: (w) => `Bid opening ${w}.`,
  application: (w) => `Applications due ${w}.`,
  question: (w) => `Questions due ${w}.`,
  briefing: (w) => `Briefing ${w}.`,
  document_request: (w) => `Document requests due ${w}.`,
  other: (w) => `Other deadline ${w}.`,
};
export const BID_KINDS = ["bid_in_person", "mail_arrival", "electronic", "application"]; // D-97: the dates that count as the deadline

export function deadlineLine(i: Item): string | null {
  const when = i.datetime ? formatWhen(i.datetime) : null;
  if (!when) return null;
  return (DEADLINE[i.kind ?? "other"] ?? DEADLINE.other!)(when);
}

// "Must: ..." for a requirement, "Cannot bid if: ..." for a disqualification. An item with no stored
// polarity keeps the neutral wording rather than guessing.
export const eligibilityLine: ItemLine = (i, tr) =>
  text((en) => (i.polarity === "requirement" ? `Must: ${en}.` : i.polarity === "disqualification" ? `Cannot bid if: ${en}.` : `Eligibility item: ${en}.`))(i, tr);
const dueLine: ItemLine = (i) => {
  const t = deadlineLine(i);
  return t ? { text: t, mt: false } : null;
};

// submission_modes has no items from the pipeline: its answer is the normalized codes.
const MODES: Record<string, string> = { in_person: "in person", mail: "by mail", electronic: "electronic" };
function modesText(f: Field): string | null {
  const n = f.normalized as { modes?: string[]; mail_not_allowed?: boolean } | null | undefined;
  const parts = (n?.modes ?? []).flatMap((m) => MODES[m] ?? []);
  if (n?.mail_not_allowed) parts.push("mail is not accepted");
  return parts.length ? parts.join(", ") : null;
}

// issuer, what is procured, deadline, eligibility, how it is awarded, how to submit
const SLOTS: Slot[] = [
  { field: "issuer_org", value: (en) => `Issued by ${en}.` },
  { field: "title", value: (en) => `The RFP is for: ${en}.` },
  { field: "procurement_type", value: (en) => `Procurement type: ${en}.` },
  { field: "deadlines", item: dueLine },
  { field: "eligibility", item: eligibilityLine },
  { field: "award_method", value: (en) => `Award method: ${en}.` },
  { field: "submission_modes", made: modesText, value: (v) => `How to submit: ${v}.`, item: text((v) => `How to submit: ${v}.`) },
];

// The field's value for a template, best first: code-made, then the Fields card's answer, then the Japanese value.
function valueOf(f: Field, slot: Slot, tr: Items | null, sentences: Fixture["sentences"]): En | null {
  const made = slot.made?.(f);
  if (made) return { text: made, mt: false };
  if (!f.value_en && !f.value_ja) return null;
  return collapsedLine({ ...f, items: [] }, tr, () => null, sentences).en ?? asJa(f.value_ja);
}

// Earliest bid deadline that is today or later; if all are past, the latest one (shown as Closed).
// Only Verified deadlines count. daysLeft counts calendar days from today's date.
export function daysLeft(iso: string, today = new Date()): number {
  const [y, m, d] = iso.split("-").map(Number) as [number, number, number];
  const start = Date.UTC(today.getFullYear(), today.getMonth(), today.getDate());
  return Math.round((Date.UTC(y, m - 1, d) - start) / 86400000);
}

export type Due = { when: string; days: number };
// A deadline the user confirmed counts too, one event at a time, when the field as a whole is not Source checked (P-052).
export function bidDeadline(fx: Fixture, state: (f: Field) => State, today = new Date(), confirmed: ReadonlySet<string> = new Set(fx.confirmed)): Due | null {
  const f0 = fx.fields.find((x) => x.field === "deadlines");
  const f = f0 && withConfirmedItems(f0, state(f0), confirmed);
  if (!f) return null;
  const dates = f.items
    .filter((i) => i.kind && BID_KINDS.includes(i.kind) && i.datetime)
    .map((i) => i.datetime as string)
    .filter((d) => formatWhen(d))
    .sort();
  const upcoming = dates.find((d) => daysLeft(d.slice(0, 10), today) >= 0);
  const pick = upcoming ?? dates[dates.length - 1];
  return pick ? { when: formatWhen(pick) as string, days: daysLeft(pick.slice(0, 10), today) } : null;
}

// The field itself when it is Source checked; for deadlines that are not, only the events the user confirmed (null when none).
function withConfirmedItems(f: Field, st: State, confirmed: ReadonlySet<string>): Field | null {
  if (st === "verified") return f;
  if (f.status !== "present") return null;
  const items = f.items.filter((i, n) => i.review || (f.field === "deadlines" && confirmed.has(i.reviewKey ?? eventKey(`d${n}`))));
  return items.length ? { ...f, items } : null;
}

export function buildSummary(fx: Fixture, state: (f: Field) => State, tr: Items | null = null, confirmed: ReadonlySet<string> = new Set(fx.confirmed)): Summary {
  const lines: Line[] = [];
  const unused: Summary["unused"] = [];
  for (const slot of SLOTS) {
    const f0 = fx.fields.find((x) => x.field === slot.field);
    if (!f0) continue;
    const f = withConfirmedItems(f0, state(f0), confirmed);
    if (!f) {
      unused.push({ field: f0.field, note: null });
      continue;
    }
    // One entry per item for list fields; otherwise one entry from the field's own value.
    let entries: { line: En | null; ids: string[] }[] = [];
    if (slot.item && (f.items.length || !slot.value)) {
      entries = f.items.map((i) => ({ line: slot.item!(i, tr), ids: i.citations.length ? i.citations : f.citations }));
    } else if (slot.value) {
      const got = valueOf(f, slot, tr, fx.sentences);
      // The chip opens the sentence that holds the Japanese value, as the Fields tab does.
      if (got) entries = [{ line: { ...got, text: slot.value(tidy(got.text)) }, ids: valueFirst(f.citations, f.value_ja, fx.sentences) }];
    }
    const before = lines.length;
    entries.forEach((e, n) => {
      const sid = e.ids.find((id) => id in fx.sentences);
      const s = sid ? fx.sentences[sid] : undefined;
      if (e.line && sid && s) lines.push({ ...e.line, ja: !!e.line.ja, key: `${f.field}:${n}`, sid, page: s.page });
    });
    if (lines.length === before) unused.push({ field: f.field, note: "Verified, but no line could be built from the stored values" });
  }
  return { lines, unused };
}
