// Where the sidecar, llama-server and the model files are, in a dev run and in a packaged app (D-112).
// Pure functions: every input is a parameter, so tests can use mac, win and linux values.
import * as path from "node:path";

export type Layout = {
  isPackaged: boolean;
  platform: string; // process.platform
  resourcesPath: string; // process.resourcesPath, packaged only
  userData: string; // app.getPath("userData")
  repoRoot: string; // dev only
};

const pathFor = (platform: string) => (platform === "win32" ? path.win32 : path.posix);

/** "llama-server" -> "llama-server.exe" on Windows. */
export const exeName = (base: string, platform: string): string => (platform === "win32" ? `${base}.exe` : base);

export type SidecarCommand = { command: string; args: string[]; cwd: string | undefined };

/** Packaged: the frozen sidecar in resources, no uv, no cwd. Dev: `uv run python -m sidecar` from the repo. */
export function sidecarCommand(l: Layout, extra: string[]): SidecarCommand {
  const p = pathFor(l.platform);
  if (l.isPackaged) return { command: p.join(l.resourcesPath, "sidecar", exeName("shiori-sidecar", l.platform)), args: extra, cwd: undefined };
  return { command: "uv", args: ["run", "python", "-m", "sidecar", ...extra], cwd: l.repoRoot };
}

/** The sidecar's environment: a copy without FASTAPI_OTEL_AUTO_CONFIGURE and OTEL_*, so nothing inherited can turn on
 * telemetry. Case is ignored, as Windows ignores it. */
export const sidecarEnv = (env: Record<string, string | undefined>): Record<string, string | undefined> =>
  Object.fromEntries(Object.entries(env).filter(([k]) => !/^(OTEL_|FASTAPI_OTEL_AUTO_CONFIGURE$)/i.test(k)));

/** The llama-server shipped inside the app; null in dev (the PATH search is used there). */
export function bundledLlama(l: Layout): string | null {
  return l.isPackaged ? pathFor(l.platform).join(l.resourcesPath, "llama", exeName("llama-server", l.platform)) : null;
}

/** The folder that holds store/ and settings.json (storage_design.md section 2). Windows: under LOCALAPPDATA, joined
 * with the last part of userData; a missing or relative value (`\dir` and `C:dir` too) gives "no_local_folder", never
 * userData, which roams. Elsewhere: userData. */
export function storageBase(platform: string, env: Record<string, string | undefined>, userData: string): string | "no_local_folder" {
  if (platform !== "win32") return userData;
  const local = env.LOCALAPPDATA;
  if (!local || !path.win32.isAbsolute(local) || path.win32.parse(local).root.length < 2) return "no_local_folder";
  return path.win32.join(local, path.win32.basename(userData));
}

/** The folder model files are looked for in: <userData>/models when packaged, <repo>/models in dev. */
export const modelsDir = (l: Layout): string => pathFor(l.platform).join(l.isPackaged ? l.userData : l.repoRoot, "models");

const ASCII = /^[\x20-\x7e]+$/; // printable ASCII, spaces included ("Application Support" is fine; full-width characters are not)

/**
 * Where the OCR files live (P-041, D-145), or "no_ascii_folder" when no usable folder exists. NDLOCR-Lite may fail to
 * start when its path holds full-width characters (D-36), and a Windows user name can be Japanese, which puts it in
 * `userData`. So on Windows a `userData` with anything but printable ASCII is not used: the engine goes under
 * `%ProgramData%\Shiori\ocr`, which has no user name in it (the folder is then owned by whoever installed OCR first; another
 * Windows user can use it but not replace it). On macOS and Linux `userData` is used as it is: the engine loaded and read a
 * page from a Japanese folder name on macOS (D-36, again in P-041); Linux is untested. In dev it is the repo's checkout, or
 * `SHIORI_OCR_DIR` (dev only, like SHIORI_MODELS_DIR), so an install can be tried in an empty folder.
 */
export function ocrDir(l: Layout, env: Record<string, string | undefined>): string | "no_ascii_folder" {
  const p = pathFor(l.platform);
  if (!l.isPackaged) return env.SHIORI_OCR_DIR || p.join(l.repoRoot, "models", "ndlocr-lite");
  if (l.platform !== "win32") return p.join(l.userData, "ocr");
  const own = path.win32.join(l.userData, "ocr");
  if (ASCII.test(own)) return own;
  const pd = env.ProgramData || env.PROGRAMDATA || "C:\\ProgramData";
  const shared = path.win32.join(pd, "Shiori", "ocr");
  return path.win32.isAbsolute(pd) && path.win32.parse(pd).root.length >= 3 && ASCII.test(shared) ? shared : "no_ascii_folder";
}
