import { badges } from "./review";
import { deadlineRows } from "./deadlines";
import { valueFirst } from "./fieldview";
import { noteOf, STATE_TEXT, STATE_TIP, stateOf } from "./status";
import { formatWhen } from "./summary";
import type { Fixture } from "./types";

// One row per deadline item, sorted by date. A row is a button that calls the same cite function as the
// Fields view and the Summary chips, so the PDF opens at the cited sentence with the highlight.
// Each row has its own state (P-052). When the deadlines call did not finish, it says so and offers Retry.
export function DeadlinesPanel({ fx, onCite, confirmed, onRetry, retrying }: { fx: Fixture; onCite: (sid: string) => void; confirmed: ReadonlySet<string>; onRetry: () => void; retrying: boolean }) {
  const rows = deadlineRows(fx, (f) => stateOf(f, fx.sentences, confirmed), formatWhen, valueFirst, confirmed);
  if (rows.length === 0) {
    const f = fx.fields.find((x) => x.field === "deadlines");
    const st = f ? stateOf(f, fx.sentences, confirmed) : "not_found";
    return (
      <div className="list">
        <p className="empty">
          {f?.review ? "No deadlines remain after review." : st === "unfinished" ? "Shiori couldn't finish checking for deadlines." : "No deadlines were found in this document. Check the notice or bid instructions."}
          {(st === "other_document" || st === "unfinished") && <> <span className={`pill pill-${st}`} title={STATE_TIP[st]}>{STATE_TEXT[st]}</span></>}
        </p>
        {f && noteOf(f) && <p className="meta">{noteOf(f)}</p>}
        {st === "unfinished" && <button className="btn" disabled={retrying} onClick={onRetry}>{retrying ? "Retrying" : "Retry"}</button>}
      </div>
    );
  }
  return (
    <div className="list">
      <ul className="dllist">
        {rows.map((r) => (
          <li key={r.key}>
            <button className="dlrow" data-sid={r.sid ?? undefined} disabled={!r.sid} onClick={() => r.sid && onCite(r.sid)} aria-label={`${r.kind}: show the source${r.page ? ` on page ${r.page}` : ""}`}>
              <span className="dlkind">{r.kind}</span>
              <span className={`pill pill-${r.state}`} title={r.review ? undefined : STATE_TIP[r.state]}>{r.review ? badges[r.review] : STATE_TEXT[r.state]}</span>
              {r.confirmed && r.state === "needs_review" && <span className="pill pill-verified" title="You confirmed this event">Confirmed</span>}
              <span className="dlwhen">{r.when ?? "No date stored"}</span>
              {r.local && <span className="dllocal">({r.local})</span>}
              {r.ja && <span className="ja" lang="ja">{r.ja}</span>}
              {r.page && <span className="pgchip">p. {r.page}</span>}
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}
