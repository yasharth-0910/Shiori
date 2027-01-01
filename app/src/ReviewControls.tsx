import { KIND_LABEL } from "./deadlines";
import { badges, change, isList, itemRows, itemValue, originalValue } from "./review";
import type { Field, Fixture, Item, Polarity } from "./types";

export type Draft = { key: string; value: string; sid: string; kind?: string; polarity?: Polarity; removed?: boolean };

export function ReviewControls({ raw, field, draft, edit, save, cite }: {
  raw: Fixture; field: Field; draft: Draft | null; edit: (d: Draft | null) => void;
  save: (fx: Fixture) => void; cite: (id: string) => void;
}) {
  const id = field.field;
  const f = raw.fields.find(x => x.field === id)!;
  const rows = itemRows(raw, f);
  const list = isList(f);
  const deadline = id === "deadlines";
  const begin = (key: string, value: string, item?: Item, removed = false) =>
    edit({ key, value: deadline ? value.slice(0,16) : value, sid: "", removed,
      kind: deadline ? item?.kind ?? "other" : undefined, polarity: item?.polarity ?? undefined });
  const actions = (key: string, confirm: boolean) => <>
    {confirm && <button className="btn" onClick={() => save(change(raw, key, "confirm"))}>Confirm</button>}
    <button className="btn" onClick={() => save(change(raw, key, { state: "rejected" }))}>Reject</button>
  </>;
  const value = draft?.value.trim() ?? "";
  const date = value.slice(0,10);
  const valid = !deadline || draft?.removed || (/^\d{4}-\d{2}-\d{2}(T([01]\d|2[0-3]):[0-5]\d)?$/.test(value)
    && !isNaN(Date.parse(date)) && new Date(date).toISOString().startsWith(date));
  const addedKey = id + ":a" + (1 + Math.max(0, ...rows.map(r => Number(r.key.split(":a")[1]) || 0)));
  const editor = draft && <div className="reviewEdit" ref={node => { if (node && draft.removed) node.scrollIntoView({ block: "nearest" }); }}>
      <strong>{draft.removed ? "Remove item" : deadline ? "Date in Japan (YYYY-MM-DD or YYYY-MM-DDTHH:mm)" : "Corrected value"}</strong>
      {!draft.removed && <>
        <textarea autoFocus className="input" aria-label="Corrected value" maxLength={10000} value={draft.value}
          onChange={e => edit({...draft, value: e.target.value})} />
        {deadline && <select aria-label="Deadline kind" value={draft.kind} onChange={e => edit({...draft, kind:e.target.value})}>
          {Object.entries(KIND_LABEL).map(([k,v]) => <option key={k} value={k}>{v}</option>)}</select>}
        {id === "eligibility" && <select aria-label="Condition" value={draft.polarity ?? ""} onChange={e => edit({...draft, polarity:e.target.value as Polarity || undefined})}>
          <option value="">Neutral</option><option value="requirement">Requirement</option><option value="disqualification">Disqualification</option></select>}
      </>}
      <p role="status">{draft.sid ? raw.sentences[draft.sid]?.text_orig : Object.keys(raw.sentences).length ? "Choose a highlighted sentence or a sentence in the source pane." : "No source sentences available for this document."}</p>
      <button className="btn" disabled={!valid || !value || !draft.sid} onClick={() => save(change(raw, draft.key, {
        state:"corrected", value: deadline && value.length === 16 ? value + ":00+09:00" : value,
        sid:draft.sid, kind:draft.kind, polarity:draft.polarity, removed:draft.removed,
      }))}>Save correction</button>
      <button className="btn" onClick={() => edit(null)}>Cancel</button>
    </div>;
  return <div className="reviews">
    {!list && <>
      <p>Original · {originalValue(f) || "No value"}</p>
      {field.review === "corrected" && <p>Reviewed · {field.value_en}</p>}
      {field.review && f.citations.map(s => <button className="btn" key={s} onClick={() => cite(s)}>{s}</button>)}
    </>}
    <div className="reviewActions">
      {actions(id, f.status === "present" && (!field.review || raw.reviews?.[id]?.state === "rejected"))}
      {list ? <button className="btn" onClick={() => begin(addedKey, "")}>Add item</button>
        : <button className="btn" onClick={() => begin(id, originalValue(field) || originalValue(f))}>Correct</button>}
      <button className="btn" onClick={() => save(change(raw, id, "reset"))}>Back to original</button>
    </div>
    {(draft?.key === id || draft?.key === addedKey) && editor}
    {list && <p className="meta">Confirm or reject the whole list above. Review individual items below.</p>}
    {list && rows.map(({ key, item, original, review, corrected }, n) => <div className="reviewItem" key={key}>
      <strong>Item {n + 1} </strong>
      {!review && <span className="pill pill-needs_review">Needs review</span>}
      {review && <span className={"pill pill-" + review}>{badges[review]}</span>}
      {deadline && original && <span> · {KIND_LABEL[original.kind ?? "other"]}</span>}
      <p>{original ? "Original · " + itemValue(original) : "Added item"}</p>
      {corrected && <button className="btn" onClick={() => cite(corrected.sid)}>
        {corrected.removed ? "Removed" : [corrected.kind && KIND_LABEL[corrected.kind], corrected.value].filter(Boolean).join(" · ")} · {corrected.sid}</button>}
      {original?.citations.map(s => <button className="btn" key={s} onClick={() => cite(s)}>{s}</button>)}
      <div className="reviewActions">
        {original && actions(key, !review || review === "rejected")}
        <button className="btn" onClick={() => begin(key, itemValue(item ?? original), item ?? original)}>Correct</button>
        {item && <button className="btn" onClick={() => begin(key, itemValue(item) || "Remove", item, true)}>Remove</button>}
        {(corrected || raw.reviews?.[key] || raw.confirmed?.includes(key) || review === "confirmed") && <button className="btn" onClick={() => save(change(raw, key, "reset"))}>{original ? "Reset item" : "Undo addition"}</button>}
      </div>
      {draft?.key === key && editor}
    </div>)}

  </div>;
}
