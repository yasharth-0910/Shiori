// A snapshot replaces the previous reviews, so a reset also survives reopening.
export type Review = { state: "rejected" } | {
  state: "corrected";
  sid: string;
  value: string;
  kind?: string;
  polarity?: "requirement" | "disqualification";
  removed?: boolean;
};
export type Reviews = Record<string, Review>;

export function parseReviews(input: unknown): Reviews {
  if (!input || typeof input !== "object" || Array.isArray(input)) throw new Error("bad_reviews");
  const reviews: Reviews = {};
  for (const [key, r] of Object.entries(input)) {
    if (!/^[a-z][a-z_]{0,39}(?::[da]\d{1,6})?$/.test(key) || !r) throw new Error("bad_review_key");
    if (r.state === "rejected") reviews[key] = { state: "rejected" };
    else {
      if (r.state !== "corrected" || typeof r.sid !== "string" || !r.sid || r.sid.length > 256 ||
          typeof r.value !== "string" || !r.value.trim() || r.value.length > 10000 ||
          (r.kind !== undefined && !/^[a-z_]{1,40}$/.test(String(r.kind))) ||
          (r.polarity !== undefined && !["requirement", "disqualification"].includes(r.polarity))) throw new Error("bad_review");
      reviews[key] = { state: "corrected", value: r.value, sid: r.sid,
        ...(r.kind ? {kind: String(r.kind)} : {}), ...(r.polarity ? {polarity: r.polarity} : {}),
        ...(r.removed === true ? {removed: true} : {}) };
    }
  }
  if (JSON.stringify(reviews).length > 1000000) throw new Error("reviews_too_large");
  return reviews;
}
