import { notApplicable, scalarAnswer, type En, type Items } from "./fieldview.ts";
import { stateOf, type State } from "./status.ts";
import type { Field, Fixture } from "./types";

// UI labels only. Groups follow docs/field_schema.md; the pipeline stores no section per field.
const META: Record<string, [label: string, group: string]> = {
  title: ["Title", "Overview"],
  issuer_org: ["Issuer", "Overview"],
  contracting_officer: ["Contracting officer", "Overview"],
  notice_date: ["Notice date", "Overview"],
  procurement_type: ["Procurement type", "Overview"],
  award_method: ["Award method", "Overview"],
  item_category: ["Item category", "Overview"],
  scope_summary: ["Scope", "Overview"],
  spec_access: ["Specification access", "Overview"],
  eligibility: ["Eligibility", "Eligibility"],
  unified_qualification: ["Unified qualification", "Eligibility"],
  wto_covered: ["WTO agreement", "Eligibility"],
  performance_period: ["Performance period", "Schedule"],
  delivery_deadline: ["Delivery deadline", "Schedule"],
  delivery_location: ["Delivery location", "Schedule"],
  deadlines: ["Deadlines", "Schedule"],
  submission_modes: ["Submission methods", "Submission"],
  required_documents: ["Required documents", "Submission"],
  contact: ["Contact", "Submission"],
  bid_bond: ["Bid bond", "Terms"],
  performance_bond: ["Performance bond", "Terms"],
  tax_basis: ["Tax basis", "Terms"],
  language_currency: ["Language and currency", "Terms"],
};

export const labelOf = (f: Field): string => META[f.field]?.[0] ?? f.field.replace(/_/g, " ");
export const groupOf = (f: Field): string => META[f.field]?.[1] ?? "Other";

export const STATES: State[] = ["verified", "needs_review", "unfinished", "not_found", "other_document"];

export function countStates(fx: Fixture, confirmed: ReadonlySet<string> = new Set(fx.confirmed)): Record<State, number> {
  const out: Record<State, number> = { verified: 0, needs_review: 0, unfinished: 0, not_found: 0, other_document: 0 };
  for (const f of fx.fields) if (f.review || !notApplicable(f, fx.doc_type)) out[stateOf(f, fx.sentences, confirmed)]++;
  return out;
}

// What the Library and the header show for a scalar field: `shown` is the text the Fields tab answers with (English when
// there is one, else the Japanese value; null only with no value at all), `ja` the document's own Japanese.
export type Shown = { shown: En | null; ja: string | null };
function shownOf(fx: Fixture, id: string, tr: Items | null): Shown {
  const f = fx.fields.find((x) => x.field === id);
  return { shown: f ? scalarAnswer(f, tr) : null, ja: f?.value_ja ?? null };
}
export const titleOf = (fx: Fixture, tr: Items | null = null) => shownOf(fx, "title", tr);
export const issuerOf = (fx: Fixture, tr: Items | null = null) => shownOf(fx, "issuer_org", tr);
