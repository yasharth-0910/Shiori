// Export: a CSV of every field and an .ics of the dated deadline items. Pure functions, no I/O, no network, no logging.
// Anything the app already owns (state pill, label, answer line) is passed in so this file has no value imports
// node's test runner cannot resolve (see summary.ts, deadlines.ts).
import { badges, itemRows, itemValue, originalValue, reviewed } from "./review.ts";
import type { DeadlineRow } from "./deadlines";
import type { State } from "./status";
import type { Field, Fixture, Item } from "./types";

export type CsvDeps = {
  original?: Fixture;
  state: (f: Field) => State;
  stateText: Record<State, string>;
  label: (f: Field) => string;
  scalar: (f: Field) => { text: string; mt: boolean; ja?: boolean } | null; // scalarAnswer(f, translations)
  itemLine: (i: Item) => string | null; // deadlineLine
  note?: (f: Field) => string | null; // why a field has no answer, or that the model wrote it (status.noteOf)
  events?: DeadlineRow[]; // deadlineRows: with them the deadlines field gets one CSV row per event, each with its own state
};

const NL = "\r\n";
export const BOM = "\uFEFF";

// RFC 4180 quoting. A cell that starts with = + - @ (or tab/CR) would run as a formula in Excel, and the text
// comes from an untrusted document, so it gets a leading apostrophe.
export function csvCell(v: string): string {
  const safe = /^[=+\-@\t\r]/.test(v) ? `'${v}` : v;
  return /[",\r\n]/.test(safe) ? `"${safe.replace(/"/g, '""')}"` : safe;
}

export const CSV_HEADER = ["Field", "English value", "Original Japanese value", "State", "Page", "Source sentence ID", "Source sentence (Japanese)", "Note"];

const uniq = <T>(xs: T[]): T[] => [...new Set(xs)];

// One row per field. A list field joins its items, one per line; sentence ids and sentences line up one per line.
// With `events`, the deadlines field is one row per event instead, each with its own state (P-052).
export function fieldsCsv(fx: Fixture, d: CsvDeps): string {
  const cells = (f: Field, ids: string[], en: string, ja: string, state: State, note: string | null) => {
    const found = ids.filter((id) => id in fx.sentences);
    const pages = uniq(found.map((id) => fx.sentences[id]!.page).filter((p) => p > 0)).sort((a, b) => a - b);
    return [d.label(f), en, ja, d.stateText[state], pages.join("; "), ids.join("\n"), found.map((id) => fx.sentences[id]!.text_orig).join("\n"), note ?? ""];
  };
  // The app passes the original document for an audit row even when the item was removed.
  const raw = d.original ?? (fx.reviews ? fx : undefined);
  if (raw) {
    const current = reviewed(raw);
    const header = [...CSV_HEADER, "Original value", "Reviewed value", "Review state"];
    const audit = raw.fields.flatMap((original, n) => {
      const f = current.fields[n]!;
      const rows = itemRows(raw, original);
      if (rows.length) return rows.map(({ original: before, item, review, corrected }) => {
        const decision = raw.reviews?.[f.field]?.state === "rejected" ? "rejected" : review;
        const ids = corrected ? [corrected.sid] : before?.citations ?? [];
        const en = item ? d.itemLine(item) ?? item.text_en ?? "" : "";
        const state = decision ? badges[decision] : "Unreviewed";
        const row = cells(f, ids, en, before?.text_ja ?? "", d.state(f), corrected?.removed ? "Removed" : decision ? null : d.note?.(f) ?? null);
        if (decision) row[3] = state;
        return [...row, itemValue(before), decision && item ? itemValue(item) : "", state];
      });
      const answer = d.scalar(f);
      const row = cells(f, f.review === "rejected" ? original.citations : f.citations,
        answer && !answer.ja ? answer.text + (answer.mt ? " [machine translation]" : "") : "",
        original.value_ja ?? "", d.state(f), d.note?.(f) ?? null);
      if (f.review) row[3] = badges[f.review];
      return [[...row, originalValue(original), f.review && f.review !== "rejected" ? originalValue(f) : "",
        f.review ? badges[f.review] : "Unreviewed"]];
    });
    return BOM + [header, ...audit].map(r => r.map(csvCell).join(",")).join(NL) + NL;
  }
  const rows = fx.fields.flatMap((f) => {
    const note = d.note?.(f) ?? null;
    if (f.field === "deadlines" && d.events && f.items.length) {
      return f.items.map((i, n) => cells(f, uniq(i.citations), d.itemLine(i) ?? i.text_en ?? "", i.text_ja ?? "", d.events!.find((e) => e.key === `d${n}`)?.state ?? d.state(f), d.events!.find((e) => e.key === `d${n}`)?.confirmed ? "Written by the local model. You confirmed this event." : note));
    }
    const ids = uniq([...f.citations, ...f.items.flatMap((i) => i.citations)]);
    let en = "";
    let ja = f.value_ja ?? "";
    if (f.items.length) {
      en = f.items.map((i) => d.itemLine(i) ?? i.text_en ?? "").filter(Boolean).join("\n");
      ja = f.items.map((i) => i.text_ja ?? "").filter(Boolean).join("\n");
    } else {
      const a = d.scalar(f);
      if (a && !a.ja) en = a.mt ? `${a.text} [machine translation]` : a.text;
    }
    return [cells(f, ids, en, ja, d.state(f), note)];
  });
  return BOM + [CSV_HEADER, ...rows].map((r) => r.map(csvCell).join(",")).join(NL) + NL;
}

// ---- .ics ----

const esc = (s: string) => s.replace(/\\/g, "\\\\").replace(/;/g, "\\;").replace(/,/g, "\\,").replace(/\r?\n/g, "\\n");

// Fold at 75 octets (RFC 5545 3.1): never inside a UTF-8 character, and the leading space of a continuation line counts.
export function fold(line: string): string {
  const enc = new TextEncoder();
  const out: string[] = [];
  let cur = "";
  let n = 0;
  for (const ch of line) {
    const b = enc.encode(ch).length;
    if (n + b > 75) {
      out.push(cur);
      cur = " ";
      n = 1;
    }
    cur += ch;
    n += b;
  }
  out.push(cur);
  return out.join("\r\n");
}

const TZ = ["BEGIN:VTIMEZONE", "TZID:Asia/Tokyo", "BEGIN:STANDARD", "DTSTART:19700101T000000", "TZOFFSETFROM:+0900", "TZOFFSETTO:+0900", "TZNAME:JST", "END:STANDARD", "END:VTIMEZONE"];

const stamp = (d: Date) => d.toISOString().replace(/[-:]/g, "").replace(/\.\d{3}Z$/, "Z");

// "2026-10-16T17:00:00+09:00" -> timed in Asia/Tokyo; "2026-10-02" -> an all-day event. The stored time is Japan time
// as written, so the clock part is taken as it is. ponytail: a stored offset other than +09:00 is not checked (the extractor only writes +09:00).
function when(iso: string): string | null {
  const m = /^(\d{4})-(\d{2})-(\d{2})(?:T(\d{2}):(\d{2}))?/.exec(iso);
  if (!m) return null;
  if (m[4]) return `DTSTART;TZID=Asia/Tokyo:${m[1]}${m[2]}${m[3]}T${m[4]}${m[5]}00`;
  const next = new Date(Date.UTC(Number(m[1]), Number(m[2]) - 1, Number(m[3]) + 1)).toISOString().slice(0, 10).replace(/-/g, "");
  return `DTSTART;VALUE=DATE:${m[1]}${m[2]}${m[3]}\r\nDTEND;VALUE=DATE:${next}`;
}

// One event per row that has a stored date; rows without one are left out. rows come from deadlineRows.
// A Needs review row is left out unless the user confirmed that event (row.confirmed, P-052).
export function deadlinesIcs(fx: Fixture, rows: DeadlineRow[], title: string, now: Date): { text: string; count: number } {
  const seen = new Map<string, number>();
  const events: string[] = [];
  for (const r of rows) {
    const start = r.iso ? when(r.iso) : null;
    if (!start || (r.state === "needs_review" && !r.confirmed)) continue;
    // Stable across exports: document hash + sentence id (+ a counter when one sentence holds several items).
    const base = `${fx.doc_id.slice(0, 16)}-${r.sid ?? "nosid"}`;
    const k = seen.get(base) ?? 0;
    seen.set(base, k + 1);
    const desc = [r.page ? `Page ${r.page}` : null, r.ja ? `Original date text: ${r.ja}` : null, "Extracted by Shiori. Check against the document."].filter(Boolean).join("\n");
    events.push(
      [
        "BEGIN:VEVENT",
        `UID:${base}-${k}@shiori.local`,
        `DTSTAMP:${stamp(now)}`,
        start,
        `SUMMARY:${esc(`${r.kind}: ${title}`)}`,
        `DESCRIPTION:${esc(desc)}`,
        "END:VEVENT",
      ].join("\r\n"),
    );
  }
  const body = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Shiori//Deadlines//EN", "CALSCALE:GREGORIAN", ...TZ, ...events, "END:VCALENDAR"].join("\r\n");
  return { text: body.split("\r\n").map(fold).join("\r\n") + "\r\n", count: events.length };
}

// "<document name>_fields.csv": the PDF's name without .pdf, with characters file systems reject replaced.
export const exportName = (pdf: string, suffix: "fields.csv" | "deadlines.ics"): string =>
  `${pdf.replace(/\.pdf$/i, "").replace(/[\\/:*?"<>|\u0000-\u001f]/g, "_").trim() || "document"}_${suffix}`;
