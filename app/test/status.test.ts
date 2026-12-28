// Run: npm test (node strips the types). Imports the pure status rule only.
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { test } from "node:test";
import { OCR_NOTE, readByOcr } from "../src/ocrinfo.ts";
import { countStates } from "../src/fields.ts";
import { docTypeText, eventKey, isModelWritten, noteOf, STATE_TEXT, STATE_TIP, stateOf, unusualSection } from "../src/status.ts";

const sentences = { p1_s5: { page: 1, text_orig: "x", section_path: [], section_titles: [], boxes: [] } };
const field = (over: object) => ({
  field: "title",
  status: "present" as const,
  value_en: "T",
  value_ja: "T",
  items: [],
  citations: ["p1_s5"],
  checks: [
    { name: "schema_valid", passed: true },
    { name: "value_in_citation", passed: true },
  ],
  ...over,
});

test("all stored checks passed and cited id present: verified", () => {
  assert.equal(stateOf(field({}), sentences), "verified");
});

test("a cited sentence read by OCR: needs review, with the OCR note as the reason (D-146)", () => {
  const scanned = { ...sentences, p2_s1: { ...sentences.p1_s5, ocr: true } };
  const f = field({ citations: ["p2_s1"] });
  assert.equal(stateOf(f, scanned), "needs_review");
  assert.equal(readByOcr(f, scanned), true);
  assert.ok(OCR_NOTE.startsWith("Read by OCR"));
});

test("an OCR sentence cited only by a list item still blocks verified; a text-layer sentence does not", () => {
  const scanned = { ...sentences, p2_s1: { ...sentences.p1_s5, ocr: true } };
  const item = { citations: ["p2_s1"] };
  assert.equal(stateOf(field({ items: [item] }), scanned), "needs_review");
  assert.equal(stateOf(field({ items: [{ citations: ["p1_s5"] }] }), scanned), "verified");
  assert.equal(stateOf(field({ citations: ["p1_s5"] }), { ...scanned, p1_s5: { ...scanned.p1_s5, ocr: false } }), "verified");
});

test("not found stays not found when the document was scanned", () => {
  const scanned = { ...sentences, p2_s1: { ...sentences.p1_s5, ocr: true } };
  assert.equal(stateOf(field({ status: "absent", citations: [] }), scanned), "not_found");
});

test("hand-altered row: value_in_citation failed -> needs review", () => {
  const f = field({
    checks: [
      { name: "schema_valid", passed: true },
      { name: "value_in_citation", passed: false },
    ],
  });
  assert.equal(stateOf(f, sentences), "needs_review");
});

test("only heading_cue fails: needs review (D-76), note still available", () => {
  const f = field({
    checks: [
      { name: "schema_valid", passed: true },
      { name: "value_in_citation", passed: true },
      { name: "heading_cue", passed: false },
    ],
  });
  assert.equal(stateOf(f, sentences), "needs_review");
  assert.equal(unusualSection(f), true);
  assert.equal(unusualSection(field({})), false);
});

test("contact picked from two offices (two_offices failed): needs review, not an unusual section (P-030)", () => {
  const f = field({
    checks: [
      { name: "schema_valid", passed: true },
      { name: "value_in_citation", passed: true },
      { name: "two_offices", passed: false },
    ],
  });
  assert.equal(stateOf(f, sentences), "needs_review");
  assert.equal(unusualSection(f), false);
});

test("only a failed non-gating check (field_applicable) does not block either", () => {
  const f = field({ checks: [{ name: "value_in_citation", passed: true }, { name: "field_applicable", passed: false }] });
  assert.equal(stateOf(f, sentences), "verified");
});

test("only soft checks stored: not verified", () => {
  assert.equal(stateOf(field({ checks: [{ name: "heading_cue", passed: true }] }), sentences), "needs_review");
});

test("cited id missing from the fixture -> not verified", () => {
  assert.equal(stateOf(field({ citations: ["p9_s9"] }), sentences), "needs_review");
  const item = { text_ja: "a", text_en: "b", citations: ["p9_s9"] };
  assert.equal(stateOf(field({ items: [item] }), sentences), "needs_review");
});

test("no stored checks -> not verified", () => {
  assert.equal(stateOf(field({ checks: [] }), sentences), "needs_review");
});

test("absent and see_other_document keep their own states", () => {
  assert.equal(stateOf(field({ status: "absent", citations: [] }), sentences), "not_found");
  assert.equal(stateOf(field({ status: "see_other_document" }), sentences), "other_document");
});

// Procurement type in the dev fixture: Section 2 sentence plus a Section 8 sentence, heading_cue false.
test("procurement type shape (p1_s13 + p4_s19, heading_cue false): needs review, note kept", () => {
  const two = {
    p1_s13: sentences.p1_s5,
    p4_s19: sentences.p1_s5,
  };
  const f = field({
    field: "procurement_type",
    citations: ["p1_s13", "p4_s19"],
    checks: [
      { name: "schema_valid", passed: true },
      { name: "citations_exist", passed: true },
      { name: "value_in_citation", passed: true },
      { name: "values_roundtrip", passed: true },
      { name: "heading_cue", passed: false },
    ],
  });
  assert.equal(stateOf(f, two), "needs_review");
  assert.equal(unusualSection(f), true);
});

// The fixture is gitignored (it holds document text), so this runs only where it exists.
test("real fixture: procurement_type is needs review", { skip: !existsSync("public/fixture.json") }, () => {
  const fx = JSON.parse(readFileSync("public/fixture.json", "utf8"));
  const f = fx.fields.find((x: { field: string }) => x.field === "procurement_type");
  assert.equal(stateOf(f, fx.sentences), "needs_review");
  assert.equal(unusualSection(f), true);
});

test("docTypeText gives plain words for the three detected types and passes an unknown one through", () => {
  assert.equal(docTypeText("notice"), "Notice");
  assert.equal(docTypeText("bid_instructions"), "Bid instructions");
  assert.equal(docTypeText("spec"), "Specification");
  assert.equal(docTypeText("tender_page"), "tender_page");
});

// ---- P-052 ----

test("P-052: the screen says Source checked; the internal state name stays verified", () => {
  assert.equal(stateOf(field({}), sentences), "verified");
  assert.equal(STATE_TEXT.verified, "Source checked");
  assert.match(STATE_TIP.verified!, /inside the cited sentence/);
  assert.match(STATE_TIP.verified!, /has not checked the meaning/);
});

test("P-052: a list item the model wrote opens as Needs review, and is Source checked only after the user confirms it", () => {
  const f = field({ field: "eligibility", source: "model", items: [{ citations: ["p1_s5"] }] });
  assert.equal(stateOf(f, sentences), "needs_review");
  assert.equal(stateOf(f, sentences, new Set()), "needs_review");
  assert.equal(stateOf(f, sentences, new Set(["deadlines"])), "needs_review"); // another field's confirm does not count
  assert.equal(stateOf(f, sentences, new Set(["eligibility"])), "verified");
  // a failed check still blocks it after the confirm
  const bad = field({ source: "model", checks: [{ name: "value_in_citation", passed: false }] });
  assert.equal(stateOf(bad, sentences, new Set(["title"])), "needs_review");
  assert.match(noteOf(f)!, /Not confirmed yet/);
  assert.match(noteOf(f, new Set(["eligibility"]))!, /You confirmed it/);
});

test("P-052: rules answers and scalar answers are unchanged", () => {
  assert.equal(stateOf(field({ source: null }), sentences), "verified"); // title: a scalar field, never marked
  assert.equal(stateOf(field({}), sentences), "verified");
  assert.equal(noteOf(field({})), null);
});

test("P-052: a saved list answer with no source flag is model-written too, so it is Needs review until confirmed", () => {
  for (const name of ["eligibility", "deadlines", "required_documents"]) {
    const f = field({ field: name, items: [{ citations: ["p1_s5"] }] }); // no `source`: a result saved before the flag
    assert.equal(isModelWritten(f), true, name);
    assert.equal(stateOf(f, sentences), "needs_review", name);
    assert.equal(stateOf(f, sentences, new Set([name])), "verified", name);
    assert.match(noteOf(f)!, /Not confirmed yet/);
  }
  assert.equal(isModelWritten(field({ field: "title" })), false);
  assert.equal(isModelWritten(field({ field: "eligibility", source: "model" })), true);
});

test("P-052: a timeout, a truncated answer and a failed request are Couldn't finish checking; a finished empty call is Not found", () => {
  const gone = (absent_reason?: string) => field({ status: "absent", citations: [], checks: [], absent_reason });
  for (const r of ["timeout", "truncated", "request_failed"]) assert.equal(stateOf(gone(r) as never, sentences), "unfinished", r);
  for (const r of ["completed_empty", "all_rejected", undefined]) assert.equal(stateOf(gone(r) as never, sentences), "not_found", String(r));
  assert.equal(STATE_TEXT.unfinished, "Couldn't finish checking");
  assert.equal(noteOf(gone("truncated") as never), "The model's answer was cut off.");
  assert.equal(noteOf(gone("all_rejected") as never), "The model answered, but every item failed the checks.");
  assert.equal(noteOf(gone() as never), null);
});

test("P-052: a result saved before this change still opens: its list answers need a confirm, everything else is as it was", () => {
  const old = { field: "eligibility", status: "present" as const, value_en: null, value_ja: "x", items: [{ text_ja: "x", text_en: null, citations: ["p1_s5"] }], citations: [], checks: [{ name: "schema_valid", passed: true }] };
  assert.equal(stateOf(old, sentences), "needs_review");
  assert.equal(stateOf({ ...old, status: "absent", items: [], checks: [] }, sentences), "not_found");
  const fx = { doc_id: "d", pdf: "d.pdf", sentences, fields: [old, { ...old, field: "title", items: [] }] };
  assert.deepEqual(countStates(fx), { verified: 1, needs_review: 1, unfinished: 0, not_found: 0, other_document: 0 });
  // the confirms saved with the document (fx.confirmed) are what the counts use
  assert.deepEqual(countStates({ ...fx, confirmed: ["eligibility"] }), { verified: 2, needs_review: 0, unfinished: 0, not_found: 0, other_document: 0 });
  assert.equal(eventKey("d2"), "deadlines:d2");
});
