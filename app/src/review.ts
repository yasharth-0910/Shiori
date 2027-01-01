import type { Field, Fixture, Item } from "./types";
import type { Review } from "../electron/reviews";

export const badges = { confirmed: "Confirmed by you", corrected: "Corrected by you", rejected: "Rejected" };
export const isList = (f: Field) => !!f.items.length || ["deadlines", "eligibility", "required_documents"].includes(f.field);
export const originalValue = (f: Field) => f.value_ja ?? f.value_en ?? (f.normalized ? JSON.stringify(f.normalized) : "");
export const itemValue = (i?: Item) => i?.datetime ?? i?.text_ja ?? i?.text_en ?? "";

export function change(fx: Fixture, key: string, action: Review | "confirm" | "reset"): Fixture {
  const reviews = { ...fx.reviews };
  const confirmed = new Set(fx.confirmed);
  const field = key.split(":")[0]!;
  if (key !== field && confirmed.has(field) && action === "reset") {
    confirmed.delete(field);
    fx.fields.find(f => f.field === field)?.items.forEach((_, n) => confirmed.add(field + ":d" + n));
  }
  if (action === "reset") {
    for (const k of [...Object.keys(reviews), ...confirmed]) {
      if (k === key || k.startsWith(key + ":")) {
        delete reviews[k];
        confirmed.delete(k);
      }
    }
  } else if (action === "confirm") {
    if (reviews[field]?.state === "rejected") delete reviews[field];
    confirmed.add(key);
    if (reviews[key]?.state === "rejected") delete reviews[key];
  } else {
    if (action.state === "corrected" && !Object.hasOwn(fx.sentences, action.sid)) throw new Error("Missing sentence");
    if (reviews[field]?.state === "rejected") delete reviews[field];
    confirmed.delete(key);
    reviews[key] = action;
  }
  return { ...fx, reviews, confirmed: [...confirmed] };
}

// Original indices never move. Newly added items use a separate key space.
export function itemRows(fx: Fixture, f: Field) {
  const keys = f.items.map((_, n) => f.field + ":d" + n);
  keys.push(...Object.keys(fx.reviews ?? {}).filter(k => k.startsWith(f.field + ":a")));
  return keys.map((key, n) => {
    const original = f.items[n];
    const r = fx.reviews?.[key];
    const corrected = r?.state === "corrected" ? r : undefined;
    const review: Item["review"] = fx.reviews?.[f.field]?.state === "rejected" ? "rejected" : r?.state ?? (fx.confirmed?.some(k => k === key || k === f.field) ? "confirmed" : undefined);
    const item: Item | undefined = corrected ? {
      text_en: corrected.value, text_ja: null, citations: [corrected.sid],
      kind: corrected.kind, polarity: corrected.polarity,
      datetime: f.field === "deadlines" ? corrected.value : null,
    } : original;
    const active = item && !corrected?.removed && review !== "rejected" && fx.reviews?.[f.field]?.state !== "rejected";
    return { key, original, review, corrected, item: active ? { ...item, review, reviewKey: key } : null };
  });
}

export function reviewed(fx: Fixture): Fixture {
  if (!fx.confirmed?.length && !Object.keys(fx.reviews ?? {}).length) return fx;
  return { ...fx, fields: fx.fields.map((f): Field => {
    const r = fx.reviews?.[f.field];
    const confirmed = fx.confirmed?.includes(f.field);
    if (r?.state === "rejected") return { ...f, review: "rejected", status: "absent", value_en: null, value_ja: null, normalized: null, items: [], citations: [] };
    if (r?.state === "corrected") return { ...f, review: "corrected", status: "present", value_en: r.value, value_ja: null, normalized: null, citations: [r.sid], checks: [] };
    if (isList(f)) {
      const rows = itemRows(fx, f);
      if (rows.some(row => row.review)) {
        const items = rows.flatMap(row => row.item ?? []);
        const all = rows.every(row => row.review);
        const review = !all ? undefined : rows.every(row => row.review === "rejected") ? "rejected"
          : rows.every(row => row.review === "confirmed") ? "confirmed" : "corrected";
        return { ...f, items, review, status: items.length ? "present" : "absent", citations: items.flatMap(i => i.citations) };
      }
    }
    return confirmed ? { ...f, review: "confirmed" } : f;
  }) };
}
