// Types the renderer and main share for the model download (D-100). No imports, like registry.ts, so src/ can use them.
export type Phase = "idle" | "downloading" | "verifying" | "done" | "failed";
export type DownloadError = "offline" | "interrupted" | "http_error" | "hash_mismatch" | "disk" | "unpack";
export type DownloadState = { id: string | null; phase: Phase; received: number; total: number; error: DownloadError | null };
export type ImportResult = { ok: true; id: string } | { ok: false; reason: "not_gguf" | "unknown_file" | "disk" };
// The OCR pack as the screens see it (D-145): what main knows, never a path. `available` is false when this computer has no folder
// OCR can be installed in (a Windows user name with full-width characters and no ASCII ProgramData folder).
export type OcrInfo = { installed: boolean; available: boolean; name: string; sizeBytes: number; host: string; sha256: string; license: string; credit: string; download: DownloadState };
