// Run: npm test. The optional OCR download (P-041, D-145): the transfer and its checks against a local server on 127.0.0.1
// (hash mismatch, a cut-off download, a resume), the unpack (what the extractor refuses), and the install folder, including a
// Windows user name in Japanese. Tiny fake packs: nothing here downloads or reads the real 138 MB file.
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, writeFileSync } from "node:fs";
import * as http from "node:http";
import type { AddressInfo } from "node:net";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { gzipSync } from "node:zlib";
import { createDownloader } from "../electron/download.ts";
import { installPack, ocrInstalled } from "../electron/ocr.ts";
import { ocrDir, type Layout } from "../electron/paths.ts";
import { OCR_PACK, validatePack, type PackEntry } from "../electron/registry.ts";
import { extractTarGz } from "../electron/untar.ts";
import { ocrView, readByOcr } from "../src/ocrinfo.ts";
import type { Field, Sentence } from "../src/types.ts";

// ---- a tiny tar writer: just enough ustar to make good and bad packs --------------------------------------------------
function entry(name: string, data: Buffer, o: { type?: string; badSum?: boolean; prefix?: string } = {}): Buffer {
  const h = Buffer.alloc(512);
  h.write(name, 0, "utf8");
  h.write("0000644\0", 100);
  h.write("0000000\0", 108);
  h.write("0000000\0", 116);
  h.write(`${data.length.toString(8).padStart(11, "0")}\0`, 124);
  h.write("00000000000\0", 136);
  h.write("        ", 148);
  h.write(o.type ?? "0", 156);
  h.write("ustar\0", 257);
  h.write("00", 263);
  if (o.prefix) h.write(o.prefix, 345);
  let sum = 0;
  for (const b of h) sum += b;
  h.write(`${(o.badSum ? sum + 1 : sum).toString(8).padStart(6, "0")}\0 `, 148);
  const pad = Buffer.alloc((512 - (data.length % 512)) % 512);
  return Buffer.concat([h, data, pad]);
}
const END = Buffer.alloc(1024);
const tgz = (...parts: Buffer[]) => gzipSync(Buffer.concat([...parts, END]));
const sha = (b: Buffer) => createHash("sha256").update(b).digest("hex");
const tmp = (what: string) => mkdtempSync(join(tmpdir(), `shiori-ocr-${what}-`));

// The fake pack: three files, big enough that a cut-off lands mid-body. Incompressible, so the gzip is big too.
const BIG = Buffer.from(Array.from({ length: 400_000 }, (_, i) => (i * 7919 + (i >> 5) * 31 + ((i * i) >> 9)) & 255));
const FILES: [string, Buffer][] = [
  ["src/ocr.py", Buffer.from("print('engine')\n")],
  ["src/model/a.onnx", BIG],
  ["LICENCE", Buffer.from("CC BY 4.0\n")],
];
const GOOD = tgz(...FILES.map(([n, d]) => entry(n, d)));
const UNPACKED = FILES.reduce((n, [, d]) => n + d.length, 0);
const packFor = (archive: Buffer, over: Partial<PackEntry> = {}): PackEntry => ({
  ...OCR_PACK,
  file: "fake-pack.tar.gz",
  url: "http://127.0.0.1:1/pack",
  sha256: sha(archive),
  sizeBytes: archive.length,
  unpackedBytes: UNPACKED,
  required: FILES.map(([n]) => n),
  ...over,
});

// ---- a local server: /start redirects to /pack, honours Range, can cut the connection --------------------------------
type Plan = { body: Buffer; cutAfter?: number };
async function serve(plan: () => Plan) {
  const seen: { url: string; range: string | undefined }[] = [];
  const server = http.createServer((req, res) => {
    seen.push({ url: req.url ?? "", range: req.headers.range });
    if (req.url === "/start") return void res.writeHead(302, { location: "/pack" }).end();
    const { body, cutAfter } = plan();
    const m = /^bytes=(\d+)-$/.exec(req.headers.range ?? "");
    const from = m ? Number(m[1]) : 0;
    const part = body.subarray(from);
    res.writeHead(m ? 206 : 200, { "content-length": part.length, ...(m ? { "content-range": `bytes ${from}-${body.length - 1}/${body.length}` } : {}) });
    if (cutAfter !== undefined && !m) res.write(part.subarray(0, cutAfter), () => res.socket?.destroy());
    else res.end(part);
  });
  await new Promise<void>((r) => server.listen(0, "127.0.0.1", r));
  const port = (server.address() as AddressInfo).port;
  return { seen, port, close: () => new Promise<void>((r) => (server.closeAllConnections(), server.close(() => r()))) };
}

function setup(port: number, archive: Buffer, over: Partial<PackEntry> = {}, installRoot = tmp("root")) {
  const pack = packFor(archive, { url: `http://127.0.0.1:${port}/start`, ...over });
  const dir = join(installRoot, "ocr");
  const logs: string[] = [];
  const dl = createDownloader({
    registry: [pack],
    tempDir: join(installRoot, "downloads"),
    allowLoopbackHttp: true,
    install: (_m, file) => installPack(file, dir, pack),
    installed: () => ocrInstalled(dir, pack),
    log: (e, d) => logs.push(`${e} ${JSON.stringify(d)}`),
  });
  return { pack, dir, dl, logs, installRoot, part: join(installRoot, "downloads", "fake-pack.tar.gz.part") };
}

// ---- the transfer ---------------------------------------------------------------------------------------------------
test("ocr 1: a good pack is verified, unpacked into the folder, and the download file is deleted", async () => {
  const s = await serve(() => ({ body: GOOD }));
  const t = setup(s.port, GOOD);
  await t.dl.start("ndlocr-lite");
  assert.equal(t.dl.status().phase, "done");
  assert.ok(ocrInstalled(t.dir, t.pack));
  assert.deepEqual(readFileSync(join(t.dir, "src", "model", "a.onnx")), BIG);
  assert.equal(existsSync(t.part), false);
  assert.equal(existsSync(`${t.dir}.new`), false, "no work folder left");
  assert.deepEqual(s.seen.map((r) => r.url), ["/start", "/pack"], "followed the redirect");
  assert.ok(t.logs.every((l) => !l.includes("127.0.0.1") && !l.includes(t.installRoot)), "logs name no URL or path");
  await assert.rejects(async () => t.dl.start("ndlocr-lite"), /already_installed/);
  await s.close();
});

test("ocr 2: a hash mismatch installs nothing and deletes the download", async () => {
  const evil = tgz(entry("src/ocr.py", Buffer.from("import os\n")), entry("src/model/a.onnx", BIG), entry("LICENCE", Buffer.from("x")));
  const s = await serve(() => ({ body: evil }));
  const t = setup(s.port, GOOD, { sizeBytes: evil.length }); // the registry pins GOOD's hash, the server sends something else
  await t.dl.start("ndlocr-lite");
  assert.equal(t.dl.status().phase, "failed");
  assert.equal(t.dl.status().error, "hash_mismatch");
  assert.equal(existsSync(t.dir), false);
  assert.equal(existsSync(t.part), false);
  await s.close();
});

test("ocr 3: a cut-off download keeps its partial file, installs nothing, and the next try resumes with a Range request", async () => {
  let cut: number | undefined = 50_000;
  const s = await serve(() => ({ body: GOOD, cutAfter: cut }));
  const t = setup(s.port, GOOD);
  await t.dl.start("ndlocr-lite");
  assert.equal(t.dl.status().phase, "failed");
  assert.equal(t.dl.status().error, "interrupted");
  assert.equal(existsSync(t.dir), false, "nothing half-installed");
  assert.ok(existsSync(t.part), "the partial file is kept for the resume");
  const kept = readFileSync(t.part).length;
  assert.ok(kept > 0 && kept < GOOD.length);
  cut = undefined;
  await t.dl.start("ndlocr-lite");
  assert.equal(t.dl.status().phase, "done");
  assert.ok(ocrInstalled(t.dir, t.pack));
  assert.equal(s.seen.at(-1)?.range, `bytes=${kept}-`);
  await s.close();
});

test("ocr 4: a pack with the right hash but a missing required file installs nothing and keeps the verified file for a retry", async () => {
  const lacking = tgz(entry("src/ocr.py", Buffer.from("x\n")), entry("LICENCE", Buffer.from("x")));
  const s = await serve(() => ({ body: lacking }));
  const t = setup(s.port, lacking, { unpackedBytes: 3 });
  await t.dl.start("ndlocr-lite");
  assert.equal(t.dl.status().error, "unpack");
  assert.equal(existsSync(t.dir), false);
  assert.equal(existsSync(`${t.dir}.new`), false, "the work folder is removed");
  assert.ok(existsSync(t.part), "the verified file stays: a retry does not download again");
  await s.close();
});

test("ocr 5: a download is refused while one is running and for an id that is not the pack", async () => {
  const s = await serve(() => ({ body: GOOD }));
  const t = setup(s.port, GOOD);
  assert.throws(() => t.dl.start("https://example.com/x"), /unknown_model/);
  assert.throws(() => t.dl.start({ id: "ndlocr-lite" }), /unknown_model/);
  const first = t.dl.start("ndlocr-lite");
  assert.throws(() => t.dl.start("ndlocr-lite"), /download_busy/);
  await first;
  await s.close();
});

// ---- the unpack -----------------------------------------------------------------------------------------------------
const extract = async (archive: Buffer, max = 1e9) => {
  const root = tmp("untar");
  const file = join(root, "p.tgz");
  writeFileSync(file, archive);
  return { root, dest: join(root, "out"), run: () => extractTarGz(file, join(root, "out"), max) };
};

test("untar 1: files and folders are written as named, byte for byte", async () => {
  const x = await extract(tgz(entry("a", Buffer.alloc(0), { type: "5" }), entry("a/b.txt", Buffer.from("hello")), entry("c.bin", BIG)));
  assert.deepEqual(await x.run(), { files: 2, bytes: 5 + BIG.length });
  assert.equal(readFileSync(join(x.dest, "a", "b.txt"), "utf8"), "hello");
  assert.deepEqual(readFileSync(join(x.dest, "c.bin")), BIG);
});

test("untar 2: it refuses anything outside the expected shape, and nothing is written outside the folder", async () => {
  const cases: [string, Buffer, RegExp][] = [
    ["a parent folder", tgz(entry("../evil.txt", Buffer.from("x"))), /unsafe_name/],
    ["a path inside a parent folder", tgz(entry("a/../../evil.txt", Buffer.from("x"))), /unsafe_name/],
    ["an absolute path", tgz(entry("/tmp/evil.txt", Buffer.from("x"))), /unsafe_name/],
    ["a Windows drive path", tgz(entry("C:evil.txt", Buffer.from("x"))), /unsafe_name/],
    ["a backslash", tgz(entry("a\\b.txt", Buffer.from("x"))), /unsafe_name/],
    ["a Japanese name", tgz(entry("日本語.txt", Buffer.from("x"))), /unsafe_name/],
    ["a hidden name", tgz(entry(".hidden", Buffer.from("x"))), /unsafe_name/],
    ["a symlink", tgz(entry("link", Buffer.alloc(0), { type: "2" })), /unsupported_entry/],
    ["a pax header", tgz(entry("pax", Buffer.from("x"), { type: "x" })), /unsupported_entry/],
    ["a name prefix", tgz(entry("a.txt", Buffer.from("x"), { prefix: "deep" })), /long_name/],
    ["a bad checksum", tgz(entry("a.txt", Buffer.from("x"), { badSum: true })), /bad_checksum/],
    ["the same name twice", tgz(entry("a.txt", Buffer.from("x")), entry("a.txt", Buffer.from("y"))), /EEXIST/],
  ];
  for (const [what, archive, why] of cases) {
    const x = await extract(archive);
    await assert.rejects(x.run, why, what);
    assert.deepEqual(readdirSync(x.root).filter((n) => n !== "out" && n !== "p.tgz"), [], `${what}: wrote nothing outside the folder`);
  }
});

test("untar 3: a cut-off archive, one that is too big, and one that is not gzip are refused", async () => {
  await assert.rejects((await extract(gzipSync(Buffer.concat([entry("a", BIG)]).subarray(0, 2000)))).run, /truncated|unexpected end/); // no end marker
  await assert.rejects((await extract(GOOD.subarray(0, 30_000))).run); // gzip cut off
  await assert.rejects((await extract(GOOD, UNPACKED - 1)).run, /too_big/);
  await assert.rejects((await extract(Buffer.from("not an archive at all"))).run);
});

// ---- where it is installed: ASCII only, including a Windows user name in Japanese -----------------------------------
const win = (userData: string): Layout => ({ isPackaged: true, platform: "win32", resourcesPath: "C:\\App\\resources", userData, repoRoot: "" });

test("ocr folder 1: a Windows user data folder with only ASCII is used as it is", () => {
  assert.equal(ocrDir(win("C:\\Users\\taro\\AppData\\Roaming\\Shiori"), {}), "C:\\Users\\taro\\AppData\\Roaming\\Shiori\\ocr");
  assert.equal(ocrDir(win("C:\\Users\\Taro Yamada\\AppData\\Roaming\\Shiori"), {}), "C:\\Users\\Taro Yamada\\AppData\\Roaming\\Shiori\\ocr", "a space is fine");
});

test("ocr folder 2: a Windows user name in Japanese puts OCR under ProgramData, where no user name is", () => {
  const jp = win("C:\\Users\\山田太郎\\AppData\\Roaming\\Shiori");
  assert.equal(ocrDir(jp, { ProgramData: "C:\\ProgramData" }), "C:\\ProgramData\\Shiori\\ocr");
  assert.equal(ocrDir(jp, {}), "C:\\ProgramData\\Shiori\\ocr", "ProgramData unset: the usual one");
  assert.equal(ocrDir(win("C:\\Users\\ｔａｒｏ\\AppData\\Roaming\\Shiori"), {}), "C:\\ProgramData\\Shiori\\ocr", "full-width Latin letters count too");
  assert.equal(ocrDir(jp, { ProgramData: "D:\\データ" }), "no_ascii_folder", "ProgramData moved somewhere non-ASCII: say so, never use it");
  assert.equal(ocrDir(jp, { ProgramData: "\\relative" }), "no_ascii_folder");
  assert.equal(ocrDir(jp, { ProgramData: "ProgramData" }), "no_ascii_folder");
});

test("ocr folder 3: macOS and Linux use the user data folder, a Japanese one too (it loaded and read a page there, D-36)", () => {
  const l = (platform: string, userData: string): Layout => ({ isPackaged: true, platform, resourcesPath: "/r", userData, repoRoot: "" });
  assert.equal(ocrDir(l("darwin", "/Users/taro/Library/Application Support/Shiori"), {}), "/Users/taro/Library/Application Support/Shiori/ocr");
  assert.equal(ocrDir(l("darwin", "/Users/山田/Library/Application Support/Shiori"), {}), "/Users/山田/Library/Application Support/Shiori/ocr");
  assert.equal(ocrDir(l("linux", "/home/taro/.config/Shiori"), {}), "/home/taro/.config/Shiori/ocr");
});

test("ocr folder 4: SHIORI_OCR_DIR and the repo checkout are dev only", () => {
  const dev: Layout = { isPackaged: false, platform: "darwin", resourcesPath: "", userData: "/u", repoRoot: "/repo" };
  assert.equal(ocrDir(dev, {}), "/repo/models/ndlocr-lite");
  assert.equal(ocrDir(dev, { SHIORI_OCR_DIR: "/tmp/empty" }), "/tmp/empty");
  assert.equal(ocrDir({ ...dev, isPackaged: true }, { SHIORI_OCR_DIR: "/tmp/empty" }), "/u/ocr", "a packaged app ignores it");
});

test("ocr folder 5: the pack unpacks and verifies under a folder with a Japanese name (macOS and Linux; the Windows rule is the one above)", async () => {
  const root = join(tmp("jp"), "日本語のフォルダ");
  mkdirSync(root, { recursive: true });
  const dir = join(root, "ocr");
  const pack = packFor(GOOD);
  const file = join(root, "p.tgz");
  writeFileSync(file, GOOD);
  await installPack(file, dir, pack);
  assert.ok(ocrInstalled(dir, pack));
  assert.deepEqual(readFileSync(join(dir, "LICENCE"), "utf8"), "CC BY 4.0\n");
});

test("ocr folder 6: an install replaces a folder with a file missing, and leaves a good one alone until the new one is whole", async () => {
  const root = tmp("repl");
  const dir = join(root, "ocr");
  const pack = packFor(GOOD);
  const file = join(root, "p.tgz");
  writeFileSync(file, GOOD);
  mkdirSync(join(dir, "src"), { recursive: true });
  writeFileSync(join(dir, "src", "ocr.py"), "old");
  assert.equal(ocrInstalled(dir, pack), false, "an incomplete folder is not installed");
  await installPack(file, dir, pack);
  assert.ok(ocrInstalled(dir, pack));
  const bad = join(root, "bad.tgz");
  writeFileSync(bad, tgz(entry("src/ocr.py", Buffer.from("x"))));
  await assert.rejects(installPack(bad, dir, pack));
  assert.ok(ocrInstalled(dir, pack), "the working copy was not touched by the failed one");
});

// ---- the pinned entry and what the screens say ----------------------------------------------------------------------
test("ocr entry: the pinned pack is well formed", () => {
  assert.deepEqual(validatePack(OCR_PACK), []);
  assert.ok(OCR_PACK.url.startsWith("https://github.com/yasharth-0910/Shiori/releases/download/"));
  assert.ok(validatePack({ ...OCR_PACK, url: "http://github.com/a/b/releases/download/t/f" }).length);
  assert.ok(validatePack({ ...OCR_PACK, sha256: "ABC" }).length);
  assert.ok(validatePack({ ...OCR_PACK, required: ["../x"] }).length);
});

const field = (citations: string[], items: string[][] = []): Field => ({ field: "x", status: "present", value_en: null, value_ja: null, items: items.map((c) => ({ text_ja: null, text_en: null, citations: c })), citations, checks: [] });
const sent = (ocr?: boolean): Sentence => ({ page: 1, text_orig: "", section_path: [], section_titles: [], boxes: [], ...(ocr === undefined ? {} : { ocr }) });

test("OCR note: shown when a cited sentence was read by OCR, not otherwise, and not for results saved before the flag existed", () => {
  const ss = { s1: sent(true), s2: sent(false), s3: sent() };
  assert.equal(readByOcr(field(["s1"]), ss), true);
  assert.equal(readByOcr(field(["s2", "s3"]), ss), false);
  assert.equal(readByOcr(field(["s2"], [["s3"], ["s1"]]), ss), true, "an item's citation counts");
  assert.equal(readByOcr(field(["gone"]), ss), false);
});

test("OCR card: one view per state", () => {
  const base = { installed: false, available: true, name: "n", sizeBytes: 10, host: "h", sha256: "s", license: "l", credit: "c", download: { id: null, phase: "idle" as const, received: 0, total: 0, error: null } };
  assert.equal(ocrView(base), "ready");
  assert.equal(ocrView({ ...base, installed: true }), "installed");
  assert.equal(ocrView({ ...base, available: false }), "unavailable");
  assert.equal(ocrView({ ...base, download: { ...base.download, phase: "downloading" } }), "downloading");
  assert.equal(ocrView({ ...base, download: { ...base.download, phase: "verifying" } }), "verifying");
  assert.equal(ocrView({ ...base, download: { ...base.download, phase: "failed", error: "hash_mismatch" } }), "failed");
});
