import { readByOcr } from "./ocrinfo.ts";
import type { AbsentReason, Field, Fixture } from "./types";

// "verified" is the internal name. The screen says "Source checked" (P-052): the answer is inside the cited sentence,
// which code checked. "unfinished": the model call for this field did not finish (P-052); not the same as not found.
export type State = "verified" | "needs_review" | "unfinished" | "not_found" | "other_document";
export const STATE_TEXT: Record<State, string> = {
  verified: "Source checked",
  needs_review: "Needs review",
  unfinished: "Couldn't finish checking",
  not_found: "Not found",
  other_document: "See other document",
};
export const STATE_TIP: Partial<Record<State, string>> = {
  verified: "The answer is inside the cited sentence. A person has not checked the meaning.",
  unfinished: "The model did not finish this one (it timed out, was cut off or failed). That is not the same as the document not saying it.",
};

// The three list fields are only ever written by the model, so a list answer with no `source` flag (a result saved before the
// flag existed) is model-written too (P-052). Scalar fields are never marked: the rules or the checked scalar call wrote them.
const LISTS = new Set(["eligibility", "deadlines", "required_documents"]);
export const isModelWritten = (f: Field): boolean => f.source === "model" || (f.source == null && LISTS.has(f.field));
// The confirm key of one deadline event, as DeadlineRow.key.
export const eventKey = (rowKey: string): string => `deadlines:${rowKey}`;

// Calls that did not finish; the other reasons (all_rejected, completed_empty) are a finished call with nothing usable.
const UNFINISHED = new Set<string>(["timeout", "truncated", "request_failed"]);
export const REASON_TEXT: Record<AbsentReason, string> = {
  timeout: "The model ran out of time.",
  truncated: "The model's answer was cut off.",
  request_failed: "The request to the model failed.",
  all_rejected: "The model answered, but every item failed the checks.",
  completed_empty: "The model finished and found nothing.",
};
// Why a field has no answer, or that the model wrote it and nobody confirmed it. Shown on the card and in the CSV.
export function noteOf(f: Field, confirmed?: ReadonlySet<string>): string | null {
  if (f.review) return null;
  if (f.status === "absent") return f.absent_reason ? (REASON_TEXT[f.absent_reason] ?? null) : null;
  if (!isModelWritten(f)) return null;
  return confirmed?.has(f.field) ? "Written by the local model. You confirmed it." : "Written by the local model. Not confirmed yet.";
}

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
// A list answer the model wrote (isModelWritten) is never "verified" until the user confirms it (P-052): `confirmed` holds
// the field ids the user confirmed. Rules answers and results saved before this existed have no source and are unchanged.
export function stateOf(f: Field, sentences: Fixture["sentences"], confirmed?: ReadonlySet<string>): State {
  if (f.review && f.status === "present") return "verified";
  if (f.status === "absent") return f.absent_reason && UNFINISHED.has(f.absent_reason) ? "unfinished" : "not_found";
  if (f.status === "see_other_document") return "other_document";
  const ids = [...f.citations, ...f.items.flatMap((i) => i.citations)];
  const hard = f.checks.filter((c) => HARD.has(c.name));
  const ok = hard.length > 0 && hard.every((c) => c.passed) && ids.every((id) => id in sentences) && !f.checks.some((c) => REVIEW.has(c.name) && !c.passed) && !readByOcr(f, sentences) && (!isModelWritten(f) || !!confirmed?.has(f.field));
  return ok ? "verified" : "needs_review";
}

export function unusualSection(f: Field): boolean {
  return f.checks.some((c) => c.name === "heading_cue" && !c.passed);
}
