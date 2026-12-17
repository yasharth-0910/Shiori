// Unpacks the OCR pack (P-041, D-145): a .tar.gz made by packaging/build_ocr_pack.py. Node has no tar reader and the pack is
// one fixed shape, so this reads only that shape and refuses everything else: plain ustar, regular files and folders, short
// ASCII names. It runs after the archive's SHA-256 has matched the registry, so it is a second line, not the first.
// Never reads a path from the archive that could leave `dest`, never follows or makes a link, never logs a name.
import * as fs from "node:fs";
import * as path from "node:path";
import * as zlib from "node:zlib";

export class UntarError extends Error {}

// Segments of letters, digits, _ . - ; none starts with a dot, so "." and ".." cannot occur. No backslash, colon or space.
const SAFE = /^[A-Za-z0-9_][A-Za-z0-9_.-]*(\/[A-Za-z0-9_][A-Za-z0-9_.-]*)*$/;
const BLOCK = 512;

const text = (b: Buffer, from: number, to: number): string => {
  const s = b.subarray(from, to);
  const nul = s.indexOf(0);
  return s.subarray(0, nul < 0 ? s.length : nul).toString("latin1");
};
const octal = (b: Buffer, from: number, to: number): number => {
  const s = text(b, from, to).trim();
  if (!/^[0-7]+$/.test(s)) throw new UntarError("bad_number");
  return parseInt(s, 8);
};

function writeAll(fd: number, buf: Buffer): void {
  let at = 0;
  while (at < buf.length) at += fs.writeSync(fd, buf, at, buf.length - at);
}

/**
 * Extracts `file` into `dest` (made if missing). Throws UntarError for anything that is not the expected shape, and when
 * the files add up to more than `maxBytes`. Returns the file count and the bytes written. The caller removes `dest` on
 * failure.
 */
export async function extractTarGz(file: string, dest: string, maxBytes: number): Promise<{ files: number; bytes: number }> {
  fs.mkdirSync(dest, { recursive: true });
  let pending: Buffer = Buffer.alloc(0);
  let fd: number | null = null;
  let remaining = 0;
  let pad = 0;
  let files = 0;
  let bytes = 0;
  let ended = false;
  try {
    for await (const chunk of fs.createReadStream(file).pipe(zlib.createGunzip())) {
      if (ended) continue; // whatever follows the end marker is padding
      pending = pending.length ? Buffer.concat([pending, chunk as Buffer]) : (chunk as Buffer);
      for (;;) {
        if (remaining > 0) {
          const n = Math.min(remaining, pending.length);
          if (n === 0) break;
          writeAll(fd as number, pending.subarray(0, n));
          pending = pending.subarray(n);
          remaining -= n;
          if (remaining === 0) {
            fs.closeSync(fd as number);
            fd = null;
          }
          continue;
        }
        if (pad > 0) {
          const n = Math.min(pad, pending.length);
          if (n === 0) break;
          pending = pending.subarray(n);
          pad -= n;
          continue;
        }
        if (pending.length < BLOCK) break;
        const h = pending.subarray(0, BLOCK);
        pending = pending.subarray(BLOCK);
        if (h.every((x) => x === 0)) {
          ended = true;
          break;
        }
        // Checksum: the sum of all header bytes with the checksum field read as spaces.
        let sum = 0;
        for (let i = 0; i < BLOCK; i++) sum += i >= 148 && i < 156 ? 32 : (h[i] as number);
        if (sum !== octal(h, 148, 156)) throw new UntarError("bad_checksum");
        if (text(h, 257, 262) !== "ustar") throw new UntarError("not_ustar");
        if (text(h, 345, 500) !== "") throw new UntarError("long_name"); // a prefix field means a name longer than 100
        const name = text(h, 0, 100);
        if (!SAFE.test(name)) throw new UntarError("unsafe_name");
        const type = String.fromCharCode(h[156] as number);
        const target = path.join(dest, ...name.split("/"));
        if (type === "5") {
          fs.mkdirSync(target, { recursive: true });
          continue;
        }
        if (type !== "0" && type !== "\0") throw new UntarError("unsupported_entry"); // links, pax headers, devices
        const size = octal(h, 124, 136);
        bytes += size;
        if (bytes > maxBytes) throw new UntarError("too_big");
        fs.mkdirSync(path.dirname(target), { recursive: true });
        fd = fs.openSync(target, "wx"); // "wx": never overwrites, and never writes through a link already there
        remaining = size;
        pad = (BLOCK - (size % BLOCK)) % BLOCK;
        files++;
        if (size === 0) {
          fs.closeSync(fd);
          fd = null;
        }
      }
    }
    if (!ended || remaining > 0 || fd !== null) throw new UntarError("truncated");
    return { files, bytes };
  } finally {
    if (fd !== null) fs.closeSync(fd);
  }
}
