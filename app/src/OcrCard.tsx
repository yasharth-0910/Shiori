// The OCR download card (P-041, D-145): shown on the Models screen and, in place of the old refusal, when a PDF has scanned pages.
// It sends no URL: downloadOcr takes nothing, main downloads the one pinned file.
import { useCallback, useEffect, useState } from "react";
import { mbText, NO_FOLDER, OCR_ERRORS, ocrView } from "./ocrinfo";
import type { OcrInfo } from "./shiori.d.ts";

/** The OCR state, polled every 500 ms while a download runs. `onInstalled` fires once when it finishes. */
export function useOcr(onInstalled?: () => void): [OcrInfo | null, () => Promise<void>] {
  const [info, setInfo] = useState<OcrInfo | null>(null);
  const [seen, setSeen] = useState<boolean | null>(null);
  const refresh = useCallback(async () => {
    const i = await window.shiori?.ocrStatus();
    if (i) setInfo(i);
  }, []);
  useEffect(() => {
    void refresh();
    const t = setInterval(() => void refresh(), 500);
    return () => clearInterval(t);
  }, [refresh]);
  // Fire when it turns from "not installed" to "installed" while this screen is open, not when it was already installed.
  useEffect(() => {
    if (!info) return;
    if (seen === false && info.installed) onInstalled?.();
    if (seen !== info.installed) setSeen(info.installed);
  }, [info, seen, onInstalled]);
  return [info, refresh];
}

export function OcrCard({ info, onStart, context }: { info: OcrInfo; onStart: () => void; context: "models" | "scan" }) {
  const view = ocrView(info);
  const d = info.download;
  return (
    <div className="ocrcard">
      {context === "models" && (
        <div className="mhead">
          <b>OCR for scanned PDFs</b>
          <span className="pill">Optional</span>
          {view === "installed" && <span className="pill pill-verified">Installed</span>}
        </div>
      )}
      {context === "models" && view !== "installed" && <p className="meta">Lets Shiori read PDFs that are pictures of paper. It runs on this computer.</p>}
      {view === "installed" && context === "models" && <p className="meta">{info.name} is installed. Scanned pages are read on this computer.</p>}
      {view === "unavailable" && <p className="err">{NO_FOLDER}</p>}
      {(view === "ready" || view === "failed") && (
        <>
          <dl className="mfacts">
            <div><dt>Size</dt><dd>about {mbText(info.sizeBytes)}</dd></div>
            <div><dt>Downloads from</dt><dd>{info.host} <span className="meta">(it may pass you to its own download servers, over https)</span></dd></div>
            <div><dt>SHA-256</dt><dd className="mono hash">{info.sha256}</dd></div>
            <div><dt>Licence</dt><dd>{info.license}, National Diet Library (see Settings, Licences)</dd></div>
          </dl>
          <div className="drow l">
            <button className="btn primary" onClick={onStart}>
              {view === "failed" && d.error === "interrupted" ? "Resume download" : `Download OCR (about ${mbText(info.sizeBytes)})`}
            </button>
          </div>
          {view === "failed" && d.error && <p className="err">{OCR_ERRORS[d.error]}</p>}
        </>
      )}
      {(view === "downloading" || view === "verifying") && (
        <div role="status">
          <progress max={d.total || 1} value={view === "verifying" ? undefined : d.received} aria-label="Downloading OCR" />
          <p className="meta">{view === "verifying" ? "Checking the file (SHA-256), then unpacking it" : `${mbText(d.received)} of ${mbText(d.total)}`}</p>
        </div>
      )}
    </div>
  );
}
