// A supported model found on this computer is used where it is, not copied (P-042, D-146). What is kept is one small file in the
// user data folder: for each registry id the path, the size and the modified time the file had when its SHA-256 was checked.
// The hash is read once, when the user picks the file. At each start only the size and modified time are compared (a stat, not a
// read), the same trust the app already gives its own copy in the models folder. A file that moved, or whose size or time
// changed, is not used: the screens ask the user to pick it again, and picking it again hashes it again.
// Only Node modules and no network. Nothing here logs a path.
import * as fs from "node:fs";
import * as path from "node:path";
import type { ModelEntry } from "./registry";
import type { UseResult } from "./scantypes";

export type InPlace = { path: string; sizeBytes: number; mtimeMs: number };
export type Store = Record<string, InPlace>; // registry id -> the file as it was when it was checked

const FILE = "models-in-place.json";
const fileIn = (base: string) => path.join(base, FILE);

const valid = (r: unknown): r is InPlace => {
  const x = r as InPlace;
  return !!x && typeof x.path === "string" && path.isAbsolute(x.path) && Number.isFinite(x.sizeBytes) && Number.isFinite(x.mtimeMs);
};

/** Never throws. A missing, unreadable or odd file is an empty store, so a problem never makes a file count as checked. */
export function readStore(base: string): Store {
  try {
    const raw: unknown = JSON.parse(fs.readFileSync(fileIn(base), "utf8"));
    const out: Store = {};
    if (raw && typeof raw === "object") for (const [id, r] of Object.entries(raw)) if (valid(r)) out[id] = r;
    return out;
  } catch {
    return {};
  }
}

/** Never throws. The old file or the new one is left, never half of one. */
export function writeStore(base: string, s: Store): boolean {
  try {
    fs.mkdirSync(base, { recursive: true });
    fs.writeFileSync(`${fileIn(base)}.tmp`, JSON.stringify(s), { flush: true });
    fs.renameSync(`${fileIn(base)}.tmp`, fileIn(base));
    return true;
  } catch {
    return false;
  }
}

export type Standing = "ok" | "moved" | "changed";
export type Stat = (p: string) => { size: number; mtimeMs: number };

/** moved = nothing at the stored path now; changed = a file there with another size or modified time than when it was checked. */
export function standing(r: InPlace, stat: Stat = fs.statSync): Standing {
  let s: { size: number; mtimeMs: number };
  try {
    s = stat(r.path);
  } catch {
    return "moved";
  }
  return s.size === r.sizeBytes && s.mtimeMs === r.mtimeMs ? "ok" : "changed";
}

/**
 * Adds the files that are still as they were checked to `installed` (id -> path), without replacing a copy in a models folder
 * (existing copies keep working and win). `lost` is the ids whose stored file moved or changed and that nothing else covers.
 */
export function withInPlace(installed: Record<string, string>, store: Store, stat: Stat = fs.statSync): { installed: Record<string, string>; lost: string[] } {
  const out = { ...installed };
  const lost: string[] = [];
  for (const [id, r] of Object.entries(store)) {
    if (out[id]) continue;
    if (standing(r, stat) === "ok") out[id] = r.path;
    else lost.push(id);
  }
  return { installed: out, lost };
}

export type RegisterOptions = { file: string; catalog: ModelEntry[]; base: string; hash: (file: string) => Promise<string>; stat?: Stat; requireGguf?: boolean };

/**
 * The one SHA-256 read. A file that is not a pinned model, or that changes while it is being read, is refused and nothing is kept.
 * The caller names the file (a scan match or the picker); the size is looked at first so a wrong file is not read at all.
 * `requireGguf`: the picker only takes a name ending in .gguf (a scan match may be an Ollama blob, which has no extension).
 */
export async function registerInPlace(o: RegisterOptions): Promise<UseResult> {
  const stat = o.stat ?? fs.statSync;
  const file = path.resolve(o.file);
  if (o.requireGguf && !/\.gguf$/i.test(file)) return { ok: false, reason: "not_gguf" };
  let before: { size: number; mtimeMs: number };
  try {
    before = stat(file);
  } catch {
    return { ok: false, reason: "gone" };
  }
  const sized = o.catalog.filter((m) => m.sizeBytes === before.size);
  if (sized.length === 0) return { ok: false, reason: "unknown_file" };
  let digest: string;
  try {
    digest = await o.hash(file);
  } catch {
    return { ok: false, reason: "disk" };
  }
  const hit = sized.find((m) => m.sha256 === digest);
  if (!hit) return { ok: false, reason: "unknown_file" };
  try {
    const after = stat(file);
    if (after.size !== before.size || after.mtimeMs !== before.mtimeMs) return { ok: false, reason: "changed" };
  } catch {
    return { ok: false, reason: "gone" };
  }
  const store = readStore(o.base);
  store[hit.id] = { path: file, sizeBytes: before.size, mtimeMs: before.mtimeMs };
  return writeStore(o.base, store) ? { ok: true, id: hit.id } : { ok: false, reason: "disk" };
}
