// Pure helpers for the first-run onboarding (D-115). No React, so node --test can run them.
import type { ModelList } from "./shiori.d.ts";

export type Stage = "intro" | "find" | "ready" | "models";

// The website's privacy wording (website/index.html), shortened to what was measured (D-128).
// test/firstrun.test.ts checks each claim is still on the website. The longer note stays in the README.
export const PRIVACY_TEXT =
  "Your documents never leave your computer. No uploads, no tracking. The app goes online only to download the model (and, if you choose, the OCR files for scanned PDFs), and your documents never go with it.";

/** Onboarding opens by itself only when no model is installed (and not in the dev-check mode that skips the picker). */
export const showOnboarding = (l: ModelList): boolean => !l.skipPicker && !l.models.some((m) => m.installed);

const gb = (bytes: number) => `${(bytes / 1e9).toFixed(2)} GB`;

/** The line shown before "Use this one" copies a file: how big it is and how much room is left. */
export function copyNotice(sizeBytes: number, freeBytes: number | null): { text: string; enough: boolean } {
  const copy = `This copies the model (${gb(sizeBytes)}) into Shiori's models folder.`;
  if (freeBytes === null) return { text: `${copy} Shiori could not read the free disk space.`, enough: true };
  if (freeBytes < sizeBytes) return { text: `${copy} Free space there: ${gb(freeBytes)}. That is not enough.`, enough: false };
  return { text: `${copy} Free space there: ${gb(freeBytes)}.`, enough: true };
}

export const othersText = (n: number): string => (n <= 0 ? "" : `${n} other model ${n === 1 ? "file was" : "files were"} found that this version does not support.`);
