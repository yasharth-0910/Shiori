// Installing the OCR pack (P-041, D-145): unpack a verified archive into the OCR folder and say whether it is there.
// No network here; the transfer is download.ts. Nothing here logs a path or a file name.
import * as fs from "node:fs";
import * as path from "node:path";
import { extractTarGz } from "./untar.ts";
import type { PackEntry } from "./registry.ts";

/** True when every file the engine needs exists and is not empty. The sidecar makes the same check before it loads. */
export function ocrInstalled(dir: string, pack: Pick<PackEntry, "required">): boolean {
  return pack.required.every((r) => {
    try {
      return fs.statSync(path.join(dir, ...r.split("/"))).size > 0;
    } catch {
      return false;
    }
  });
}

/**
 * Unpacks `archive` (already hash-checked) into a sibling folder, checks it, and only then renames it to `dir`. The sidecar
 * reads `dir` at any moment, so it sees either no engine or the whole one, never half of it. An existing `dir` that failed
 * `ocrInstalled` (a deleted file) is replaced. On any failure the work folder is removed and the error is thrown.
 */
export async function installPack(archive: string, dir: string, pack: PackEntry): Promise<void> {
  const work = `${dir}.new`;
  fs.rmSync(work, { recursive: true, force: true });
  fs.mkdirSync(path.dirname(dir), { recursive: true });
  try {
    const got = await extractTarGz(archive, work, pack.unpackedBytes);
    if (got.bytes !== pack.unpackedBytes) throw new Error("unpacked_size");
    if (!ocrInstalled(work, pack)) throw new Error("files_missing");
    fs.rmSync(dir, { recursive: true, force: true });
    fs.renameSync(work, dir);
  } catch (e) {
    fs.rmSync(work, { recursive: true, force: true });
    throw e;
  }
}
