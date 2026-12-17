// Run: npm test. Onboarding rules (D-115): when it shows, the privacy sentence, the in-place notice, the moved line, the plural line.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { REGISTRY } from "../electron/registry.ts";
import { movedText, othersText, PRIVACY_TEXT, showOnboarding, useNotice } from "../src/firstrun.ts";
import type { ModelList } from "../src/shiori.d.ts";

const list = (installed: string[], skipPicker = false, moved: string[] = []): ModelList => ({
  models: REGISTRY.map((m) => ({ ...m, installed: installed.includes(m.id) })),
  moved,
  recommended: null,
  default: null,
  running: null,
  binaryFound: true,
  expected: [],
  skipPicker,
});

test("onboarding shows only when no model is installed", () => {
  assert.equal(showOnboarding(list([])), true);
  assert.equal(showOnboarding(list(["gemma-4-e4b"])), false);
  assert.equal(showOnboarding(list(["qwen3.5-9b", "gemma-4-e4b"])), false);
  assert.equal(showOnboarding(list([], true)), false); // dev check mode
});

test("the privacy paragraph is at most three sentences, and each claim is on the website", () => {
  const site = readFileSync(new URL("../../website/index.html", import.meta.url), "utf8").toLowerCase();
  assert.ok(PRIVACY_TEXT.split(". ").length <= 3);
  for (const claim of ["your documents never leave your computer", "no uploads, no tracking", "goes online", "to download the model", "your documents never go with it"]) {
    assert.ok(PRIVACY_TEXT.toLowerCase().includes(claim), `app: ${claim}`);
    assert.ok(site.includes(claim), `website: ${claim}`);
  }
  assert.ok(!PRIVACY_TEXT.includes("—"));
});

test("(P-042) the website names both downloads, started by the user, with pinned hashes", () => {
  const site = readFileSync(new URL("../../website/index.html", import.meta.url), "utf8").toLowerCase();
  for (const claim of ["to download the model", "the optional ocr files for scanned pdfs", "you start each download with a click", "pinned sha-256 hash"]) assert.ok(site.includes(claim), `website: ${claim}`);
  assert.ok(PRIVACY_TEXT.toLowerCase().includes("the ocr files for scanned pdfs"), "the app says the same about OCR");
});

test("in-place notice (D-146): says the file stays, nothing is copied, and that it is asked about again", () => {
  assert.equal(useNotice(5e9), "Shiori will use this model (5.00 GB) where it is. Nothing is copied. It checks the file once now, and asks again if the file is moved or changed.");
});

test("moved line: names the model, not a path, and only for one that is not installed", () => {
  assert.equal(movedText(list([])), "");
  const id = REGISTRY[0]!.id;
  const t = movedText(list([], false, [id]));
  assert.match(t, new RegExp(REGISTRY[0]!.name));
  assert.match(t, /moved or changed/);
  assert.ok(!t.includes("/"), "no path in the line");
  assert.equal(movedText(list([id], false, [id])), ""); // a copy in the models folder covers it
});

test("other-files line: a count only, nothing for zero", () => {
  assert.equal(othersText(0), "");
  assert.equal(othersText(1), "1 other model file was found that this version does not support.");
  assert.equal(othersText(3), "3 other model files were found that this version does not support.");
});
