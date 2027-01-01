import { reviewed } from "./review";
import { useEffect, useState } from "react";
import { issuerOf, titleOf } from "./fields";
import type { En, Items } from "./fieldview";
import { MachineEn } from "./MachineEn";
import { resultKey } from "./modelinfo";
import type { Doc } from "./saving";
import { stateOf } from "./status";
import { bidDeadline, type Due } from "./summary";
import { enLine, working } from "./translate";

type Sort = "deadline" | "recent";

// Soonest upcoming deadline first, then closed ones (most recent first), then documents with none.
const dueKey = (due: Due | null) => (!due ? 1e9 : due.days >= 0 ? due.days : 1e6 - due.days);

// English for the rows (and the top bar's open document), by result: a saved result is answered from the store, one with a running job by the sidecar's
// translation queue (which this restarts if another document cancelled it, as opening it does), polled while it works.
export function useEnglish(docs: Doc[]): Record<string, Items> {
  const [english, setEnglish] = useState<Record<string, Items>>({});
  useEffect(() => {
    let gone = false;
    let timer: ReturnType<typeof setTimeout> | undefined;
    const ask = async (rows: Doc[]) => {
      const again: Doc[] = [];
      for (const d of rows) {
        const r = await window.shiori?.translate(d.fx.doc_id, [], d.fx.model_id).catch(() => null);
        if (gone) return;
        if (!r?.ok) continue;
        setEnglish((all) => ({ ...all, [resultKey(d.fx.doc_id, d.fx.model_id)]: r.items }));
        if (working({ status: "ok", ...r })) again.push(d);
      }
      if (again.length) timer = setTimeout(() => void ask(again), 1500);
    };
    void ask(docs);
    return () => {
      gone = true;
      clearTimeout(timer);
    };
  }, [docs]);
  return english;
}

// A cell's text, marked as the Fields tab marks it when a model wrote it.
const cell = (a: En) =>
  a.mt ? <MachineEn text={a.text} note={a.tr ? (enLine(a.tr)?.note ?? null) : null} big /> : <div lang={a.ja ? "ja" : undefined}>{a.text}</div>;

type Props = {
  docs: Doc[];
  onOpen: (d: Doc) => void;
  onAdd: () => Promise<void>;
  canAdd: boolean;
  notes: string[]; // storage notices
  empty: string; // what an empty Library says
  onDelete: (docId: string) => void;
  busy: boolean;
};

export function Library({ docs, onOpen, onAdd, canAdd, notes, empty, onDelete, busy }: Props) {
  const [sort, setSort] = useState<Sort>("deadline");
  const [q, setQ] = useState("");
  const [note, setNote] = useState("");

  const english = useEnglish(docs);
  const rows = docs
    .map((d, i) => {
      const tr = english[resultKey(d.fx.doc_id, d.fx.model_id)] ?? null;
      const current = reviewed(d.fx);
      return { d, i, t: titleOf(current, tr), issuer: issuerOf(current, tr), due: bidDeadline(current, (f) => stateOf(f, d.fx.sentences, new Set(d.fx.confirmed))) };
    })
    .filter((r) => [r.t.shown?.text, r.t.ja, r.issuer.shown?.text, r.issuer.ja].join(" ").toLowerCase().includes(q.trim().toLowerCase()))
    .sort((a, b) =>
      sort === "recent" ? b.i - a.i : dueKey(a.due) - dueKey(b.due) || a.i - b.i,
    );

  const add = async () => {
    try {
      await onAdd();
      setNote("");
    } catch {
      setNote("Could not start processing. Is the sidecar available?");
    }
  };

  return (
    <div className="library">
      <div className="toprow">
        <button className="btn primary" disabled={!canAdd} title={canAdd ? "" : "Only available in the desktop app"} onClick={() => void add()}>
          Add document
        </button>
        <input className="input search" placeholder="Search documents" aria-label="Search documents" value={q} onChange={(e) => setQ(e.target.value)} />
        <div className="seg" role="group" aria-label="Sort">
          <button className={sort === "deadline" ? "on" : ""} onClick={() => setSort("deadline")}>Deadline</button>
          <button className={sort === "recent" ? "on" : ""} onClick={() => setSort("recent")}>Recently added</button>
        </div>
      </div>
      {note && <p className="meta">{note}</p>}
      {notes.map((n) => (
        <p key={n} className="pnotice libnote" role="status">{n}</p>
      ))}
      <table className="ledger">
        <thead>
          <tr>
            <th>Title</th>
            <th>Issuer</th>
            <th>Deadline</th>
            <th>Status</th>
            <th />
          </tr>
        </thead>
        <tbody>
          {rows.map(({ d, t, issuer, due }) => {
            const n = due ? due.days : null;
            return (
              <tr key={resultKey(d.fx.doc_id, d.fx.model_id)}>
                <td>
                  <div className="t-en">{t.shown ? cell(t.shown) : "Untitled"}</div>
                  {t.shown && !t.shown.ja && t.ja && <div className="t-ja" lang="ja">{t.ja}</div>}
                </td>
                <td>{issuer.shown ? cell(issuer.shown) : "—"}</td>
                <td className="num">
                  {due ? (
                    <>
                      {due.when}
                      <div className="meta">{n === null ? "" : n < 0 ? "Closed" : n === 0 ? "Due today" : n === 1 ? "1 day left" : `${n} days left`}</div>
                    </>
                  ) : (
                    "—"
                  )}
                </td>
                <td>
                  <div className="stack">
                    {d.notSaved && <span className="pill pill-needs_review">not saved</span>}
                    {d.counts.verified > 0 && <span className="pill pill-verified">{d.counts.verified} checked</span>}
                    {d.counts.needs_review > 0 && <span className="pill pill-needs_review">{d.counts.needs_review} need review</span>}
                    {d.counts.other_document > 0 && <span className="pill pill-other_document">{d.counts.other_document} see other document</span>}
                  </div>
                </td>
                <td>
                  <div className="rowactions">
                    {d.saved && (
                      <button className="btn" disabled={busy} aria-label={`Delete ${t.shown?.text ?? "document"}`} onClick={() => onDelete(d.fx.doc_id)}>
                        Delete
                      </button>
                    )}
                    <button className="btn primary" onClick={() => onOpen(d)}>Open</button>
                  </div>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
      {rows.length === 0 && <p className="empty">{docs.length ? "No documents match the search." : empty}</p>}
    </div>
  );
}
