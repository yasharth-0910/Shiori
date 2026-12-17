import { readByOcr } from "./ocrinfo.ts";
import type { Field, Fixture } from "./types";

export type State = "verified" | "needs_review" | "not_found" | "other_document";
export const STATE_TEXT: Record<State, string> = {
  verified: "Verified",
  needs_review: "Needs review",
  not_found: "Not found",
  other_document: "See other document",
};

// The document type the sidecar read from the first page (D-92), in plain words for the small chip in the Workspace.
const DOC_TYPE_TEXT: Record<string, string> = { notice: "Notice", bid_instructions: "Bid instructions", spec: "Specification" };
export const docTypeText = (t: string): string => DOC_TYPE_TEXT[t] ?? t;

// Checks that decide "verified". Any other stored check (field_applicable, ...) is shown, not gated on.
// heading_cue is not in this set, but a failed one still blocks "verified" below (D-76).
const HARD = new Set(["citations_exist", "value_in_citation", "schema_valid", "values_roundtrip"]);
// A failed one of these blocks "verified" too: heading_cue (D-76), and two_offices, which the contact rule stores
// when the block named two offices and it picked the one named for the contract (P-030).
const REVIEW = new Set(["heading_cue", "two_offices"]);

// Reads results the pipeline already stored; checks nothing itself.
// verified = a value exists, at least one hard check is stored, every stored hard check passed,
// every cited id is in the fixture, and no stored heading_cue failed (D-76: a green pill with a hidden note misled).
// With no hard check stored nothing vouches for the field.
// An answer that cites a sentence read by OCR is never verified (D-146): the checks prove the value is in the
// sentence, not that OCR read the sentence right. The reason is the OCR note the field already shows (OCR_NOTE).
export function stateOf(f: Field, sentences: Fixture["sentences"]): State {
  if (f.status === "absent") return "not_found";
  if (f.status === "see_other_document") return "other_document";
  const ids = [...f.citations, ...f.items.flatMap((i) => i.citations)];
  const hard = f.checks.filter((c) => HARD.has(c.name));
  const ok = hard.length > 0 && hard.every((c) => c.passed) && ids.every((id) => id in sentences) && !f.checks.some((c) => REVIEW.has(c.name) && !c.passed) && !readByOcr(f, sentences);
  return ok ? "verified" : "needs_review";
}

export function unusualSection(f: Field): boolean {
  return f.checks.some((c) => c.name === "heading_cue" && !c.passed);
}
