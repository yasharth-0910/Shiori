import { useState } from "react";
import type { DeadlineRow } from "./deadlines";

// Before the calendar file is written: every dated deadline that is still Needs review, with the sentence it came from.
// Nothing is ticked at first; an event the user does not tick stays out of the .ics (P-052). Cancel leaves the whole file out.
export function ConfirmEvents({ rows, onDone }: { rows: DeadlineRow[]; onDone: (keys: Set<string> | null) => void }) {
  const [picked, setPicked] = useState<Set<string>>(new Set());
  const flip = (key: string) =>
    setPicked((p) => {
      const n = new Set(p);
      if (!n.delete(key)) n.add(key);
      return n;
    });
  return (
    <div className="modal" role="dialog" aria-modal="true" aria-label="Confirm deadlines for the calendar">
      <div className="modalbox">
        <h3>Add these deadlines to the calendar?</h3>
        <p className="meta">The local model wrote these. Read the sentence, then tick the ones that are right. Unticked ones are left out of the calendar file.</p>
        <ul className="dllist">
          {rows.map((r) => (
            <li key={r.key} className="confirmrow">
              <label>
                <input type="checkbox" checked={picked.has(r.key)} onChange={() => flip(r.key)} />
                <span className="dlkind">{r.kind}</span>
                <span className="meta">{r.mode}</span>
                <span className="dlwhen">{r.when}</span>
              </label>
              {r.source && <p className="ja" lang="ja">{r.source}{r.page ? ` (p. ${r.page})` : ""}</p>}
            </li>
          ))}
        </ul>
        <div className="rowactions">
          <button className="btn primary" onClick={() => onDone(picked)}>Save calendar file ({picked.size})</button>
          <button className="btn" onClick={() => onDone(null)}>Skip the calendar file</button>
        </div>
      </div>
    </div>
  );
}
