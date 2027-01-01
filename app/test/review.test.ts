// Run: npm test. Review mode (P-054). Synthetic inputs only.
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import type { SaveDocuments } from "../electron/settings.ts";
import type { Field, Fixture, Item } from "../src/types.ts";
import { createStorage } from "../electron/storage.ts";
import { reviewed, change, badges } from "../src/review.ts";
import { buildSummary, bidDeadline, formatWhen, deadlineLine } from "../src/summary.ts";
import { fieldsCsv, deadlinesIcs } from "../src/export.ts";
import { deadlineRows } from "../src/deadlines.ts";
import { scalarAnswer, valueFirst } from "../src/fieldview.ts";
import { stateOf, STATE_TEXT } from "../src/status.ts";

const field: Field = {
  field: "title",
  status: "present",
  value_ja: "Old",
  value_en: null,
  items: [],
  citations: ["h_s1"],
  checks: [{ name: "schema_valid", passed: true }],
};
const item: Item = { text_ja: null, text_en: null, kind: "electronic", datetime: "2028-01-01", citations: ["h_s1"] };
const sentence = (text_orig: string) => ({ page: 0, text_orig, section_path: [], section_titles: [], boxes: [] });
const raw: Fixture = {
  pdf: "test.html",
  doc_id: createHash("sha256").update("test").digest("hex"),
  format: "html",
  text: "Test",
  sentences: { h_s1: sentence("First"), h_s2: sentence("Second") },
  fields: [field, { ...field, field: "deadlines", value_ja: null, items: [item, { ...item, datetime: "2028-02-02" }] }],
};
const state = (f: Field) => stateOf(f, raw.sentences);
const fix = { state: "corrected" as const, value: "New", sid: "h_s2" };
const reject = { state: "rejected" as const };
const csv = (fx: Fixture) =>
  fieldsCsv(reviewed(fx), { original: fx, state, stateText: STATE_TEXT, label: (f) => f.field, scalar: scalarAnswer, itemLine: deadlineLine });

test("P-054: legacy, confirmation, rejection, cited correction, Summary, CSV and reset", () => {
  assert.equal(reviewed(raw), raw);
  assert.equal(STATE_TEXT[state(field)], "Source checked");
  const confirmed = change(raw, "title", "confirm");
  assert.equal(badges[reviewed(confirmed).fields[0]!.review!], "Confirmed by you");
  const rejected = change(confirmed, "title", reject);
  assert.equal(buildSummary(reviewed(rejected), state).lines.length, 0);
  assert.match(csv(rejected), /Old,,Rejected/);
  assert.throws(() => change(raw, "title", { ...fix, sid: "missing" }));
  const corrected = change(rejected, "title", fix);
  const [line] = buildSummary(reviewed(corrected), state).lines;
  assert.ok(line);
  assert.match(line.text, /New/);
  assert.equal(line.sid, "h_s2");
  assert.match(csv(corrected), /Source sentence ID.*Original value,Reviewed value,Review state/);
  assert.match(csv(corrected), /h_s2,Second,,Old,New,Corrected by you/);
  assert.deepEqual(reviewed(change(corrected, "title", "reset")).fields, raw.fields);
  assert.equal(field.value_ja, "Old");
});

test("P-054: mixed list keeps event identity, due date, chosen source and calendar after removal", () => {
  let fx = change(raw, "deadlines:d1", "confirm");
  fx = change(fx, "deadlines:d0", { ...fix, removed: true });
  const current = reviewed(fx);
  const events = deadlineRows(current, state, formatWhen, valueFirst);
  assert.deepEqual(
    events.map((r) => r.key),
    ["d1"],
  );
  assert.match(csv(fx), /Removed,2028-01-01,,Corrected by you/);
  fx = change(fx, "deadlines:d1", reject);
  fx = change(fx, "deadlines:a1", { ...fix, value: "2029-03-04", kind: "electronic" });
  const next = reviewed(fx);
  assert.equal(bidDeadline(next, state, new Date("2027-01-01"))?.when, "4 Mar 2029");
  assert.equal(buildSummary(next, state).lines.at(-1)?.sid, "h_s2");
  const cal = deadlinesIcs(next, deadlineRows(next, state, formatWhen, valueFirst), "Test", new Date());
  assert.equal(cal.count, 1);
  assert.match(cal.text, /20290304/);
  assert.deepEqual(reviewed(change(fx, "deadlines", "reset")).fields, raw.fields);
});

test("P-054: encrypted Library reopen, opt-in, unchanged original and persistent reset", async (t) => {
  const base = mkdtempSync(join(tmpdir(), "shiori-review-"));
  t.after(() => rmSync(base, { recursive: true, force: true }));
  let setting: SaveDocuments = "unanswered";
  const start = () =>
    createStorage({
      base,
      platform: "darwin",
      appVersion: "test",
      safe: {
        getSelectedStorageBackend: () => "gnome_libsecret",
        isEncryptionAvailable: () => true,
        encryptString: (s) => Buffer.from(s),
        decryptString: (b) => b.toString(),
      },
      settings: {
        read: () => setting,
        write: (_, v) => {
          setting = v;
          return "saved";
        },
      },
      log: () => {},
      forget: () => {},
      confirm: async () => true,
    });
  const s = start();
  await s.fields(raw.doc_id, { modelId: "test", docType: "notice", sourcePath: "" }, async () => raw);
  assert.equal(s.setConfirmed(raw.doc_id, "test", ["deadlines:d1"], { title: fix }), false);
  assert.equal(s.listDocuments().documents.length, 0);
  assert.equal(s.setKeepDocuments(true).saved, 1);
  const again = start();
  const [doc] = again.listDocuments().documents as Fixture[];
  assert.ok(doc);
  assert.deepEqual(doc.fields, raw.fields);
  assert.equal(reviewed(doc).fields[0]!.value_en, "New");
  assert.equal(reviewed(doc).fields[1]!.items[1]!.review, "confirmed");
  assert.equal(again.setConfirmed(raw.doc_id, "test", [], {}), true);
  assert.deepEqual(reviewed(start().listDocuments().documents[0] as Fixture).fields, raw.fields);
});

test("P-054: partial review excludes untouched items and never shifts a saved tick", () => {
  const next = reviewed(change(raw, "deadlines:d0", reject));
  assert.equal(bidDeadline(next, state), null);
  assert.equal(deadlinesIcs(next, deadlineRows(next, state, formatWhen, valueFirst), "Test", new Date()).count, 0);
  const confirmed = change(raw, "deadlines", "confirm");
  const partial = reviewed(change(confirmed, "deadlines:d0", "reset"));
  assert.equal(partial.fields[1]!.items[0]!.review, undefined);
  assert.equal(partial.fields[1]!.items[1]!.review, "confirmed");
  assert.equal(buildSummary(partial, state).lines.length, 2);
});
