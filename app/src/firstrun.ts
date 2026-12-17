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

/** The line shown before "Use this one": the file stays where it is (D-146), is checked once now, and is asked about again if it moves or changes. */
export const useNotice = (sizeBytes: number): string =>
  `Shiori will use this model (${gb(sizeBytes)}) where it is. Nothing is copied. It checks the file once now, and asks again if the file is moved or changed.`;

/** What to say when a model the user chose in place can no longer be used. "" when none. Names, never paths. */
export function movedText(l: ModelList): string {
  const names = l.models.filter((m) => !m.installed && l.moved.includes(m.id)).map((m) => m.name);
  if (names.length === 0) return "";
  return `${names.join(", ")} was set up from a file elsewhere on this computer, and that file has been moved or changed. Pick it again with "Find models on this computer".`;
}

export const othersText = (n: number): string => (n <= 0 ? "" : `${n} other model ${n === 1 ? "file was" : "files were"} found that this version does not support.`);
