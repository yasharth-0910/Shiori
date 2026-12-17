// Run: npm test. A supported model is used where it is (P-042, D-146): one SHA-256 read, then size and modified time only.
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, renameSync, rmSync, statSync, utimesSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import * as path from "node:path";
import { test } from "node:test";
import { readStore, registerInPlace, standing, withInPlace } from "../electron/inplace.ts";
import { REGISTRY, type ModelEntry } from "../electron/registry.ts";

const sha = (b: Buffer) => createHash("sha256").update(b).digest("hex");
const good = Buffer.from("GGUF" + "a".repeat(2000));
const sameSizeOther = Buffer.from("GGUF" + "z".repeat(2000));
const CATALOG: ModelEntry[] = [{ ...(REGISTRY[0] as ModelEntry), id: "fake-a", name: "Fake A", file: "fake-a.gguf", sizeBytes: good.length, sha256: sha(good) }];

function world() {
  const root = mkdtempSync(path.join(tmpdir(), "shiori-inplace-"));
  const base = path.join(root, "userData");
  const elsewhere = path.join(root, "somewhere", "else");
  mkdirSync(base, { recursive: true });
  mkdirSync(elsewhere, { recursive: true });
  let hashes = 0;
  const hash = async (f: string) => (hashes++, sha(readFileSync(f)));
  const put = (name: string, b: Buffer) => {
    const f = path.join(elsewhere, name);
    writeFileSync(f, b);
    return f;
  };
  return { root, base, elsewhere, put, hash, hashes: () => hashes, done: () => rmSync(root, { recursive: true, force: true }) };
}
const later = (f: string, secs = 10) => {
  const t = new Date(statSync(f).mtimeMs + secs * 1000);
  utimesSync(f, t, t);
};

test("register: the file is hashed once, kept where it is, and no copy appears anywhere", async () => {
  const w = world();
  const f = w.put("model.gguf", good);
  const r = await registerInPlace({ file: f, catalog: CATALOG, base: w.base, hash: w.hash });
  assert.deepEqual(r, { ok: true, id: "fake-a" });
  assert.equal(w.hashes(), 1);
  assert.deepEqual(readdirSync(w.base), ["models-in-place.json"]); // user data holds the record only: no models/ folder, no .gguf
  assert.deepEqual(readdirSync(w.elsewhere), ["model.gguf"]);
  const rec = readStore(w.base)["fake-a"]!;
  assert.equal(rec.path, f);
  assert.equal(rec.sizeBytes, good.length);
  assert.equal(JSON.stringify(readStore(w.base)).includes("GGUF"), false); // no file content in the record
  w.done();
});

test("start: the stored file is used from its own folder and is not hashed again", async () => {
  const w = world();
  const f = w.put("model.gguf", good);
  await registerInPlace({ file: f, catalog: CATALOG, base: w.base, hash: w.hash });
  for (let i = 0; i < 3; i++) {
    const r = withInPlace({}, readStore(w.base));
    assert.deepEqual(r, { installed: { "fake-a": f }, lost: [] });
  }
  assert.equal(w.hashes(), 1);
  w.done();
});

test("moved file: not used, listed as lost, so the user is asked again", async () => {
  const w = world();
  const f = w.put("model.gguf", good);
  await registerInPlace({ file: f, catalog: CATALOG, base: w.base, hash: w.hash });
  renameSync(f, path.join(w.elsewhere, "renamed.gguf"));
  const store = readStore(w.base);
  assert.equal(standing(store["fake-a"]!), "moved");
  assert.deepEqual(withInPlace({}, store), { installed: {}, lost: ["fake-a"] });
  // Picking it again at the new place hashes it again and the record follows the file.
  const again = await registerInPlace({ file: path.join(w.elsewhere, "renamed.gguf"), catalog: CATALOG, base: w.base, hash: w.hash });
  assert.deepEqual(again, { ok: true, id: "fake-a" });
  assert.equal(w.hashes(), 2);
  assert.deepEqual(withInPlace({}, readStore(w.base)).lost, []);
  w.done();
});

test("changed file: other content with the same size is not used; picking it again checks the hash and refuses it", async () => {
  const w = world();
  const f = w.put("model.gguf", good);
  await registerInPlace({ file: f, catalog: CATALOG, base: w.base, hash: w.hash });
  writeFileSync(f, sameSizeOther);
  later(f); // a write moves the modified time; made certain here so the test does not depend on the clock tick
  const store = readStore(w.base);
  assert.equal(standing(store["fake-a"]!), "changed");
  assert.deepEqual(withInPlace({}, store), { installed: {}, lost: ["fake-a"] });
  const again = await registerInPlace({ file: f, catalog: CATALOG, base: w.base, hash: w.hash });
  assert.deepEqual(again, { ok: false, reason: "unknown_file" }); // the hash is no longer the pinned one
  assert.deepEqual(withInPlace({}, readStore(w.base)).lost, ["fake-a"]); // still not used
  w.done();
});

test("changed time only: asked again, and the same bytes pass the hash check and are used again", async () => {
  const w = world();
  const f = w.put("model.gguf", good);
  await registerInPlace({ file: f, catalog: CATALOG, base: w.base, hash: w.hash });
  later(f);
  assert.deepEqual(withInPlace({}, readStore(w.base)).lost, ["fake-a"]);
  assert.deepEqual(await registerInPlace({ file: f, catalog: CATALOG, base: w.base, hash: w.hash }), { ok: true, id: "fake-a" });
  assert.deepEqual(withInPlace({}, readStore(w.base)), { installed: { "fake-a": f }, lost: [] });
  w.done();
});

test("a file that changes while it is being hashed is refused and nothing is kept", async () => {
  const w = world();
  const f = w.put("model.gguf", good);
  const hashThenTouch = async (file: string) => {
    const d = await w.hash(file);
    later(file);
    return d;
  };
  assert.deepEqual(await registerInPlace({ file: f, catalog: CATALOG, base: w.base, hash: hashThenTouch }), { ok: false, reason: "changed" });
  assert.deepEqual(readStore(w.base), {});
  w.done();
});

test("a file whose size is no pinned model's is never read; a missing file is gone", async () => {
  const w = world();
  const odd = w.put("odd.gguf", Buffer.from("GGUF-other"));
  assert.deepEqual(await registerInPlace({ file: odd, catalog: CATALOG, base: w.base, hash: w.hash }), { ok: false, reason: "unknown_file" });
  assert.equal(w.hashes(), 0);
  assert.deepEqual(await registerInPlace({ file: path.join(w.elsewhere, "nope.gguf"), catalog: CATALOG, base: w.base, hash: w.hash }), { ok: false, reason: "gone" });
  assert.equal(existsSync(path.join(w.base, "models-in-place.json")), false);
  w.done();
});

test("the picker only takes a .gguf name, and refuses before reading anything", async () => {
  const w = world();
  const f = w.put("model.bin", good);
  assert.deepEqual(await registerInPlace({ file: f, catalog: CATALOG, base: w.base, hash: w.hash, requireGguf: true }), { ok: false, reason: "not_gguf" });
  assert.equal(w.hashes(), 0);
  assert.deepEqual(await registerInPlace({ file: f, catalog: CATALOG, base: w.base, hash: w.hash }), { ok: true, id: "fake-a" }); // a scan match (an Ollama blob) has no extension
  w.done();
});

test("existing copies keep working: a copy in a models folder wins and a stale record next to it is not reported lost", async () => {
  const w = world();
  const f = w.put("model.gguf", good);
  await registerInPlace({ file: f, catalog: CATALOG, base: w.base, hash: w.hash });
  rmSync(f);
  const copy = path.join(w.root, "models", "fake-a.gguf");
  assert.deepEqual(withInPlace({ "fake-a": copy }, readStore(w.base)), { installed: { "fake-a": copy }, lost: [] });
  w.done();
});

test("the store file: garbage or a relative path never counts as a checked model", () => {
  const w = world();
  const file = path.join(w.base, "models-in-place.json");
  writeFileSync(file, "{not json");
  assert.deepEqual(readStore(w.base), {});
  writeFileSync(file, JSON.stringify({ a: { path: "relative/model.gguf", sizeBytes: 1, mtimeMs: 1 }, b: { path: "/x/y.gguf", sizeBytes: "1", mtimeMs: 1 } }));
  assert.deepEqual(readStore(w.base), {});
  assert.deepEqual(readStore(path.join(w.root, "no-such-folder")), {});
  w.done();
});
