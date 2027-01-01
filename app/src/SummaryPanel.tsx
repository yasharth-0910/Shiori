import { labelOf } from "./fields";
import type { Items } from "./fieldview";
import { MachineEn } from "./MachineEn";
import { stateOf } from "./status";
import { buildSummary } from "./summary";
import { enLine } from "./translate";
import type { Fixture } from "./types";

// Lines are templates over Source checked fields only; each ends with a page chip that opens the cited sentence.
export function SummaryPanel({ fx, tr, onCite, confirmed }: { fx: Fixture; tr: Items | null; onCite: (sid: string) => void; confirmed: ReadonlySet<string> }) {
  const { lines, unused } = buildSummary(fx, (f) => stateOf(f, fx.sentences, confirmed), tr);
  const byId = new Map(fx.fields.map((f) => [f.field, f]));
  return (
    <div className="list">
      {lines.length === 0 && <p className="empty">No checked or reviewed answers to summarize yet.</p>}
      <ul className="sumlines">
        {lines.map((l) => (
          <li key={l.key}>
            {l.mt ? <MachineEn text={l.text} note={l.tr ? (enLine(l.tr)?.note ?? null) : null} /> : <span lang={l.ja ? "ja" : undefined}>{l.text}</span>}{" "}
            <button className="btn sq" aria-label={l.page ? `Show the source on page ${l.page}` : "Show the source"} onClick={() => onCite(l.sid)}>
              {l.page ? `p. ${l.page}` : "Source"}
            </button>
          </li>
        ))}
      </ul>
      {unused.length > 0 && (
        <>
          <h3 className="group">Not included in the summary</h3>
          <ul className="sumlines">
            {unused.map((u) => (
              <li key={u.field}>
                {byId.get(u.field) ? labelOf(byId.get(u.field)!) : u.field}
                {u.note && <span className="meta"> ({u.note})</span>}
              </li>
            ))}
          </ul>
        </>
      )}
    </div>
  );
}
