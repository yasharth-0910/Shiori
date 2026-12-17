// What the OCR download and OCR-read answers say on screen (P-041, D-145). Pure logic, no runtime imports (node's test runner).
import type { DownloadError, DownloadState, OcrInfo } from "../electron/downloadtypes";
import type { Field, Sentence } from "./types";

export const OCR_ERRORS: Record<DownloadError, string> = {
  offline: "No internet connection. Try again when you are online.",
  interrupted: "The download stopped. Click Download OCR to carry on where it left off.",
  http_error: "The download server did not answer as expected. Nothing was installed.",
  hash_mismatch: "The file did not match the expected SHA-256, so it was deleted. Nothing was installed.",
  disk: "Shiori could not save the file. Check that the disk has room.",
  unpack: "The OCR files could not be unpacked. Check that the disk has room, then click Download OCR again. The file you already downloaded is reused.",
};

export const NO_FOLDER = "OCR cannot be installed on this computer: every folder Shiori could put it in has characters in its name that the OCR engine may not handle (for example a user name in Japanese).";

/** "about 138 MB": whole megabytes, decimal, as the download size is quoted everywhere in the app. */
export const mbText = (bytes: number): string => `${Math.round(bytes / 1e6)} MB`;

/** The line shown next to an answer read from a scanned page. */
export const OCR_NOTE = "Read by OCR from a scanned page. Check digits and dates against the page.";

/** True when any sentence the field cites came from OCR (its value or any list item). */
export function readByOcr(f: Field, sentences: Record<string, Sentence>): boolean {
  const ids = [...f.citations, ...f.items.flatMap((i) => i.citations)];
  return ids.some((id) => sentences[id]?.ocr === true);
}

export type OcrView = "installed" | "unavailable" | "ready" | "downloading" | "verifying" | "failed";

/** One word for what the OCR card should show. `download` is the state of the OCR download, which is shared by nothing else. */
export function ocrView(i: OcrInfo): OcrView {
  if (i.installed) return "installed";
  if (!i.available) return "unavailable";
  const d: DownloadState = i.download;
  if (d.phase === "downloading") return "downloading";
  if (d.phase === "verifying") return "verifying"; // the hash check, then the unpack: one phase
  if (d.phase === "failed") return "failed";
  return "ready";
}
