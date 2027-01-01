import { useEffect, useImperativeHandle, useState } from "react";
import { badges, reviewed } from "./review";
import { ReviewControls, type Draft } from "./ReviewControls";
import { ConfirmEvents } from "./ConfirmEvents";
import { groupOf, labelOf, STATES } from "./fields";
import { collapsedLine, notApplicable, scalarAnswer, valueFirst, worthShowing, type En } from "./fieldview";
import { MachineEn } from "./MachineEn";
import { OCR_NOTE, readByOcr } from "./ocrinfo";
import { PdfView, type Find } from "./PdfView";
import { TextView } from "./TextView";
import { DeadlinesPanel } from "./DeadlinesPanel";
import { SummaryPanel } from "./SummaryPanel";
import { deadlineRows, needsConfirm, type DeadlineRow } from "./deadlines";
import { deadlinesIcs, exportName, fieldsCsv } from "./export";
import { deadlineLine, formatWhen } from "./summary";
import { STATE_TEXT, STATE_TIP, docTypeText, eventKey, noteOf, stateOf, unusualSection, type State } from "./status";
import type { ExportRef } from "./TopExport";
import { enLine, idsOf, progressNote, unavailableText, working, type TrState } from "./translate";
import type { Field, Fixture } from "./types";

type Tab = "summary" | "fields" | "deadlines";
const TABS: [Tab, string][] = [
  ["summary", "Summary"],
  ["fields", "Fields"],
  ["deadlines", "Deadlines"],
];

const Pill = ({ s }: { s: State }) => <span className={`pill pill-${s}`} title={STATE_TIP[s]}>{STATE_TEXT[s]}</span>;

// One value line per field: the English value, or a count for list fields. Never invented.
function summaryOf(f: Field): string {
  if (f.value_en) return f.value_en;
  return f.items.length ? `${f.items.length} ${f.items.length === 1 ? "entry" : "entries"}` : "";
}

// A quiet bar while a sentence waits for its English. Never the word "Translating".
const Wait = () => <div className="enwait" aria-hidden="true" />;

export function Workspace({ fx: raw, exporter, onFixture, onConfirmed }: { fx: Fixture; exporter: ExportRef; onFixture: (fx: Fixture) => void; onConfirmed: (next: Fixture) => void }) {
  const fx = reviewed(raw);
  const [draft, edit] = useState<Draft | null>(null);
  const [tab, setTab] = useState<Tab>("fields");
  const [filter, setFilter] = useState<State | keyof typeof badges | null>(null);
  const [text, setText] = useState("");
  const [open, setOpen] = useState<string | null>(null);
  const [sid, setSid] = useState<string | null>(null);
  const [find, setFind] = useState<Find | null>(null);
  const [hitCount, setHitCount] = useState(0);
  const [copied, setCopied] = useState<string | null>(null);
  const [exportNote, setExportNote] = useState<string | null>(null);
  const [icsSaved, setIcsSaved] = useState(false); // the .ics was written this time; shows Open in Calendar
  // Fields and deadline events the user confirmed (P-052): a list answer the model wrote shows Needs review until then.
  // Saved with the document, beside the answer (saveConfirmed), and read back from `fx.confirmed` when it is reopened.
  const confirmed = new Set(fx.confirmed);
  const st = (f: Field): State => stateOf(f, fx.sentences, confirmed);
  const badgeOf = (f: Field) => f.review ?? st(f);
  const filters = [...STATES, "confirmed", "corrected", "rejected"] as const;
  const counts = new Map<string, number>();
  const [retrying, setRetrying] = useState<string | null>(null); // the field whose model call is being asked again
  const [retryNote, setRetryNote] = useState<string | null>(null);
  const [asking, setAsking] = useState<{ rows: DeadlineRow[]; done: (keys: Set<string> | null) => void } | null>(null); // the export's confirm dialog
  // English for the cited sentences comes from the sidecar's background queue (D-88). The Workspace opens
  // without it, asks once on mount (which restarts a cancelled queue), polls while the queue works, and
  // asks again with a field's sentence ids when that field is opened, which moves them to the front.
  const [tr, setTr] = useState<TrState>({ status: "loading" });

  const ask = (ids: string[]): Promise<TrState> => {
    if (!window.shiori) return Promise.resolve({ status: "unavailable", reason: "no_document" });
    return window.shiori.translate(fx.doc_id, ids, fx.model_id).then(
      (r): TrState => (r.ok ? { status: "ok", items: r.items, done: r.done, total: r.total, failed: r.failed } : { status: "unavailable", reason: r.reason }),
      (): TrState => ({ status: "unavailable", reason: "failed" }),
    );
  };
  // A slower, older answer never replaces a newer one.
  const take = (n: TrState) => setTr((p) => (p.status === "ok" && n.status === "ok" && n.done < p.done ? p : n));

  useEffect(() => {
    void ask([]).then(take);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fx.doc_id]);

  // Poll while the queue has work. Depends on `tick` too, so it keeps going after a field's retry restarts a finished queue.
  const [tick, setTick] = useState(0);
  useEffect(() => {
    if (!working(tr)) return;
    const t = setTimeout(() => void ask([]).then((n) => { take(n); setTick((x) => x + 1); }), 1500);
    return () => clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [tr, tick]);

  // Why English will not come, or null. Waiting is not an error: that is drawn as a placeholder bar.
  const trNote = (f: Field) => {
    if (tr.status === "unavailable") return <p className="meta">{unavailableText(tr.reason)}</p>;
    if (tr.status === "ok" && !working(tr) && tr.failed.some((id) => idsOf(f, fx).includes(id))) return <p className="meta">{unavailableText("failed")}</p>;
    return null;
  };
  const waiting = (ids: string[]) => tr.status === "loading" || (tr.status === "ok" && ids.some((id) => !(id in tr.items)) && working(tr));
  const trItems = tr.status === "ok" ? tr.items : null;

  // One English line: model text carries the label (and the numbers/name note), code-made text does not.
  const enView = (e: En, big: boolean) =>
    e.mt ? (
      <MachineEn text={e.text} note={e.tr ? (enLine(e.tr)?.note ?? null) : null} big={big} />
    ) : (
      <div className={`${big ? "answer big" : "answer"}${e.ja ? " ja" : ""}`} lang={e.ja ? "ja" : undefined}>{e.text}</div>
    );

  // The collapsed card's one line: the entry count (lists) and the English answer, or a placeholder while it is coming.
  const collapsed = (f: Field) => {
    const l = collapsedLine(f, trItems, deadlineLine, fx.sentences);
    if (l.en && !worthShowing(l.en.text, labelOf(f), null)) l.en = null; // an English line that is just the field name says nothing
    const ids = f.items.length ? (f.items[0]?.citations ?? []) : f.citations;
    return (
      <div className="fvalue">
        {l.count && <span className="count">{l.count}</span>}
        {l.en ? enView(l.en, true) : ids.length > 0 && waiting(ids) ? <Wait /> : null}
      </div>
    );
  };

  const toggle = (f: Field) => {
    setFind(null);
    if (open === f.field) {
      setOpen(null);
      setSid(null);
    } else {
      setOpen(f.field);
      setSid(valueFirst(f.citations, f.value_ja, fx.sentences).find((id) => id in fx.sentences) ?? null);
      if (tr.status !== "unavailable") void ask(idsOf(f, fx)).then(take);
    }
  };

  const q = text.trim().toLowerCase();
  const [includeSkipped, setIncludeSkipped] = useState(false);
  const skipped = fx.fields.filter(f => !f.review && notApplicable(f, fx.doc_type));
  const applicable = includeSkipped ? fx.fields : fx.fields.filter(f => !skipped.includes(f));

  for (const f of applicable) {
    const key = badgeOf(f);
    counts.set(key, (counts.get(key) ?? 0) + 1);
  }
  const shown = applicable.filter(
    (f) =>
      (!filter || badgeOf(f) === filter) &&
      (!q || `${labelOf(f)} ${summaryOf(f)}`.toLowerCase().includes(q)),
  );
  const groups = [...new Set(shown.map(groupOf))].map((g) => [g, shown.filter((f) => groupOf(f) === g)] as const);

  const copy = (f: Field, lines: string[]) => {
    void navigator.clipboard.writeText(lines.join("\n")).then(
      () => {
        setCopied(f.field);
        setTimeout(() => setCopied((c) => (c === f.field ? null : c)), 1500);
      },
      () => setCopied(null),
    );
  };

  // An opened card: a deterministic answer on top when it adds something, then one block per cited sentence:
  // its own English line (labelled) directly above its Japanese, then the page chip and section path.
  // The block is a button that jumps the PDF to the highlight.
  const block = (id: string) => {
    const s = fx.sentences[id];
    const line = trItems?.[id] ? enLine(trItems[id]) : null;
    return (
      <button key={id} className={`src${sid === id ? " on" : ""}`} onClick={() => s && setSid(id)} disabled={!s}>
        {line ? <MachineEn text={line.text} note={line.note} /> : s && waiting([id]) ? <Wait /> : null}
        <span className="ja" lang="ja">{s?.text_orig ?? "Sentence missing from this export."}</span>
        {s && (
          <span className="srcmeta">
            <span className="pgchip">{s.page ? `p. ${s.page}` : "Text"}</span>
            <span className="meta">{s.section_path.map((p, i) => `${p} ${s.section_titles[i] ?? ""}`.trim()).join(" > ") || "No section"}</span>
          </span>
        )}
      </button>
    );
  };
  const sources = (f: Field) => {
    const label = labelOf(f);
    const firstEn = (ids: string[]) => ids.map((id) => trItems?.[id]?.en).find((x) => x) ?? null;
    // Scalar: one group, its answer is value_en or the enum label. List: one group per item, its answer is
    // the code-made line (deadlines) or the item's own English.
    const groups: { ans: En | null; ids: string[] }[] = f.items.length
      ? f.items.map((i) => ({ ans: ((m) => (m ? { text: m, mt: false } : i.text_en ? { text: i.text_en, mt: i.review !== "corrected" } : null))(deadlineLine(i)), ids: i.citations }))
      : [{ ans: scalarAnswer(f, trItems), ids: valueFirst(f.citations, f.value_ja, fx.sentences) }];
    return groups.map((g, n) => {
      const ids = g.ids.filter((id) => id in fx.sentences);
      const top = g.ans && worthShowing(g.ans.text, label, firstEn(ids)) ? g.ans : null;
      return (
        <div className="srcgroup" key={n}>
          {top && enView(top, true)}
          {top?.tr && f.value_ja && <div className="javal" lang="ja">{f.value_ja}</div>}
          {g.ids.map(block)}
        </div>
      );
    });
  };

  // One cite function for the Summary and Deadlines tabs: clears any Find and opens the sentence's highlight.
  const cite = (id: string) => {
    setFind(null);
    setSid(id);
  };
  // Retry (P-052): the model call of one field again. Works while the sidecar still has this document (the session that read it).
  const retry = async (field: string) => {
    if (!window.shiori || retrying) return;
    setRetrying(field);
    setRetryNote(null);
    try {
      if (await window.shiori.retryDocument(fx.doc_id, field)) {
        const n = await window.shiori.getFields(fx.doc_id);
        edit(null); // a field the retry rewrote has to be confirmed again
        onFixture({ ...n, model_id: raw.model_id, doc_type: raw.doc_type });
      }
      else setRetryNote("Shiori could not ask again. Retry works only in the session that read the document: add it again from the Library.");
    } catch {
      setRetryNote("Shiori could not ask again.");
    } finally {
      setRetrying(null);
    }
  };
  const save = (next: Fixture) => {
    edit(null);
    setFilter(null);
    onConfirmed(next);
    void window.shiori?.saveConfirmed(next.doc_id, next.model_id ?? null, next.confirmed ?? [], next.reviews ?? {})
      .catch(() => false).then(ok => setRetryNote(ok ? null : "Review kept for this session only."));
  };
  const pick = (id: string) => {
    if (draft) edit({ ...draft, sid: id });
    cite(id);
  };
  // Export (D-98): a CSV of every field, then an .ics of the deadline items that have a stored date. Each goes through the
  // native save dialog; cancelling the first stops. Nothing is opened afterwards.
  const doExport = async () => {
    if (!window.shiori) return;
    setExportNote(null);
    setIcsSaved(false);
    try {
      let rows = deadlineRows(fx, st, formatWhen, valueFirst, confirmed);
      const csv = fieldsCsv(fx, { original: raw, state: st, stateText: STATE_TEXT, label: labelOf, scalar: (f) => scalarAnswer(f, trItems), itemLine: deadlineLine, note: (f) => noteOf(f, confirmed), events: rows });
      if (!(await window.shiori.saveExport("csv", exportName(fx.pdf, "fields.csv"), csv))) return;
      const tf = fx.fields.find((f) => f.field === "title");
      const title = (tf && scalarAnswer(tf, trItems)?.text) || fx.pdf.replace(/\.pdf$/i, "");
      // Needs review events go into the calendar only when the user ticks each one, with its sentence in front of them (P-052).
      const pending = needsConfirm(rows);
      const keys = pending.length ? await new Promise<Set<string> | null>((done) => setAsking({ rows: pending, done })) : new Set<string>();
      setAsking(null);
      if (!keys) return setExportNote("Saved the fields file. Left out the calendar file.");
      if (keys.size) {
        save({ ...raw, confirmed: [...new Set([...confirmed, ...[...keys].map(eventKey)])] }); // a tick is a confirm: it stays with the document
        const now = new Set([...confirmed, ...[...keys].map(eventKey)]);
        rows = deadlineRows(fx, st, formatWhen, valueFirst, now);
      }
      const ics = deadlinesIcs(fx, rows, title, new Date());
      if (ics.count === 0) return setExportNote("Saved the fields file. No dated deadline is source checked or confirmed, so there is no calendar file.");
      const ok = await window.shiori.saveExport("ics", exportName(fx.pdf, "deadlines.ics"), ics.text);
      setIcsSaved(ok);
      setExportNote(ok ? `Saved the fields file and a calendar file with ${ics.count} ${ics.count === 1 ? "event" : "events"}. Check the dates against the document.` : "Saved the fields file.");
    } catch {
      setExportNote("Export failed.");
    }
  };
  useImperativeHandle(exporter, () => doExport); // the top bar's Export
  const sentence = sid ? (fx.sentences[sid] ?? null) : null;
  const doFind = (e: React.FormEvent<HTMLFormElement>, cur: Find | null) => {
    e.preventDefault();
    const v = String(new FormData(e.currentTarget).get("q") ?? "");
    setSid(null);
    setFind(cur && cur.q === v ? { q: v, step: cur.step + 1 } : { q: v, step: 0 });
  };

  return (
    <div className="work">
      <section className="left">
        <div className="tabs" role="tablist">
          {TABS.map(([t, label]) => (
            <button key={t} role="tab" aria-selected={tab === t} className={tab === t ? "on" : ""} onClick={() => { edit(null); setTab(t); }}>
              {label}
            </button>
          ))}
          <button className="exportbtn" onClick={() => void doExport()} disabled={!window.shiori} title="Save the fields as a CSV and the deadlines as a calendar file">
            Export
          </button>
          {fx.doc_type && (
            <span className="dtype" title="Guessed from the first page. A wrong guess changes which fields are looked for.">
              Read as: {docTypeText(fx.doc_type)}
            </span>
          )}
        </div>
        {exportNote && <p className="meta" role="status">{exportNote}</p>}
        {icsSaved && (
          <button className="exportbtn" onClick={() => void window.shiori?.openCalendar()} title="Open the saved calendar file with your default calendar app">
            Open in Calendar
          </button>
        )}
        {asking && <ConfirmEvents rows={asking.rows} onDone={asking.done} />}
        {retryNote && <p className="meta" role="status">{retryNote}</p>}
        {tab === "deadlines" && <DeadlinesPanel fx={fx} onCite={cite} confirmed={confirmed} onRetry={() => void retry("deadlines")} retrying={retrying === "deadlines"} />}
        {tab === "summary" && (
          <SummaryPanel fx={fx} tr={trItems} onCite={cite} confirmed={confirmed} />
        )}
        {tab === "fields" && (
          <>
            <div className="counts">
              <button className={filter === null ? "on" : ""} onClick={() => setFilter(null)}>
                All {applicable.length}
              </button>
              {filters.filter(s => counts.has(s)).map((s) => (
                <button key={s} className={filter === s ? "on" : ""} title={s in badges ? undefined : STATE_TIP[s as State]} onClick={() => setFilter(filter === s ? null : s)}>
                  {{ ...STATE_TEXT, ...badges }[s]} {counts.get(s)}
                </button>
              ))}
            </div>
            {progressNote(tr) && <p className="meta">{progressNote(tr)}</p>}
            <input className="input" placeholder="Filter fields" aria-label="Filter fields" value={text} onChange={(e) => setText(e.target.value)} />
            <div className="list">
              {!!skipped.length && <label className="meta"><input type="checkbox" checked={includeSkipped}
                onChange={e => { setIncludeSkipped(e.target.checked); setFilter(null); edit(null); }} />
                Include fields outside this document type ({skipped.length})</label>}
              {groups.length === 0 && <p className="empty">No fields match.</p>}
              {groups.map(([g, fs]) => (
                <div key={g}>
                  <h3 className="group">{g}</h3>
                  {fs.map((f) => {
                    const s = st(f);
                    const absent = s === "not_found" || s === "unfinished";
                    const isOpen = open === f.field;
                    return (
                      <div key={f.field} className={`field${isOpen ? " open" : ""}`}>
                        <button className="fhead" aria-expanded={isOpen} onClick={() => { edit(null); toggle(f); }}>
                          <span className="flabel">{labelOf(f)}</span>
                          {f.review ? <span className={"pill pill-" + f.review}>{badges[f.review]}</span> : <Pill s={s} />}
                          {!isOpen && !absent && collapsed(f)}
                        </button>
                        {isOpen && (
                          <div className="fbody">
                            <fieldset className="reviewBox" disabled={!!retrying}>
                              <ReviewControls raw={raw} field={f} draft={draft} edit={edit} save={save} cite={cite} />
                            </fieldset>
                            {absent && f.review ? null : absent ? (
                              <>
                                <p>{s === "unfinished" ? "Shiori couldn't finish checking this one." : "The document does not state this."}</p>
                                {noteOf(f) && <p className="meta">{noteOf(f)}</p>}
                                {s === "unfinished" && (
                                  <button className="btn" disabled={retrying !== null} onClick={() => void retry(f.field)}>
                                    {retrying === f.field ? "Retrying" : "Retry"}
                                  </button>
                                )}
                                <form className="findbox" onSubmit={(e) => doFind(e, find)}>
                                  <input className="input" name="q" aria-label="Find in document" placeholder="Find in document" />
                                  <button className="btn" type="submit">Find</button>
                                </form>
                                {find && (
                                  <p className="meta">
                                    {hitCount ? `Match ${(find.step % hitCount) + 1} of ${hitCount}. Press Find for the next one.` : "No matches."}
                                  </p>
                                )}
                              </>
                            ) : (
                              <>
                                {trNote(f)}
                                {sources(f)}
                                {unusualSection(f) && <p className="meta">Found in an unusual section.</p>}
                                {noteOf(f, confirmed) && <p className="meta">{noteOf(f, confirmed)}</p>}
                                {readByOcr(f, fx.sentences) && <p className="pnotice ocrnote" role="note">{OCR_NOTE}</p>}
                                <button
                                  className="btn"
                                  onClick={() =>
                                    copy(
                                      f,
                                      [...new Set([...f.citations, ...f.items.flatMap((i) => i.citations)])].flatMap((id) => fx.sentences[id]?.text_orig ?? []),
                                    )
                                  }
                                >
                                  {copied === f.field ? "Copied" : "Copy"}
                                </button>
                              </>
                            )}
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              ))}
            </div>
          </>
        )}
      </section>
      <div className="pdfpane">
      {draft && <div className="sentencePicker" aria-label="Available source sentences">
        {Object.entries(fx.sentences).sort(([,a],[,b]) => a.page - b.page).map(([id, s]) =>
          <button key={id} aria-pressed={draft.sid === id} onClick={() => pick(id)}>{s.page ? "p. " + s.page : id} · {s.text_orig}</button>)}
      </div>}
      {fx.format === "html" ? (
        <TextView text={fx.text ?? ""} enSummary={fx.en_summary ?? null} active={sentence?.anchor ?? null} find={find} onFindCount={setHitCount} />
      ) : (
        <PdfView choices={draft ? fx.sentences : undefined} pick={pick} url={fx.pdf} active={sentence} find={find} onFindCount={setHitCount} />
      )}
      </div>
    </div>
  );
}
