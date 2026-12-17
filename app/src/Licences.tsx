// Licences and credits (P-041, D-145). CC BY 4.0 asks for the credit and the licence text to travel with the files, and
// the OCR files are not in the installer, so both are shown here. The text is bundled into the renderer at build time
// (a ?raw import of app/licences/), so reading it makes no request.
import { OCR_PACK } from "../electron/registry";
import ndlLicence from "../licences/NDLOCR-Lite-LICENCE.txt?raw";

export function Licences() {
  return (
    <details className="licences">
      <summary>Licences and credits</summary>
      <p className="meta">{OCR_PACK.credit}</p>
      <p className="meta">The optional OCR download is licensed {OCR_PACK.license}. Its licence text:</p>
      <pre className="licencetext" tabIndex={0} aria-label="NDLOCR-Lite licence text">{ndlLicence}</pre>
      <p className="meta">The other components and their licences are listed in THIRD_PARTY_NOTICES.txt, in the app's resources folder.</p>
    </details>
  );
}
