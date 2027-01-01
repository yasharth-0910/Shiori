// Main process. Serves the built renderer from a local shiori:// scheme (PDF.js needs
// fetch, which file:// blocks) and cancels every request that is not shiori://.
// The renderer gets twenty-four IPC functions (preload.ts); main owns the file picker, the
// sidecar and its token (D-83), the model download (D-100), the optional OCR download (D-145) and the saved documents (D-119, D-121).
import { app, BrowserWindow, dialog, ipcMain, protocol, safeStorage, session, shell, type IpcMainInvokeEvent } from "electron";
import * as fs from "node:fs";
import * as os from "node:os";
import * as path from "node:path";
import { createHash } from "node:crypto";
import * as llama from "./llama";
import { CUSTOM_ID, createScanner, defaultChoice, discover, knownRoots, modelDirs, realWhere, systemFacts, type Found } from "./discover";
import { OCR_PACK, recommend, REGISTRY, type ModelEntry } from "./registry";
import * as sidecar from "./sidecar";
import { bundledLlama, ocrDir, storageBase, type Layout } from "./paths";
import { installPack, ocrInstalled } from "./ocr";
import { readSaveDocuments, writeSaveDocuments } from "./settings";
import { createStorage, type Queue } from "./storage";
import type { Result } from "./store";
import { runHighlightCheck } from "./hlcheck";
import { createDownloader, sha256File } from "./download";
import { readStore, registerInPlace, withInPlace } from "./inplace";
import { requestFilter } from "./netfilter";
import { savedCalendar } from "./saved";
import { userFile } from "./userfile";
import type { UseResult } from "./scantypes";
import type { OcrInfo } from "./downloadtypes";

const DIST = path.join(__dirname, "..", "dist");
const MIME: Record<string, string> = {
  ".html": "text/html",
  ".js": "text/javascript",
  ".mjs": "text/javascript",
  ".css": "text/css",
  ".json": "application/json",
  ".pdf": "application/pdf",
  ".bcmap": "application/octet-stream",
};

protocol.registerSchemesAsPrivileged([
  { scheme: "shiori", privileges: { standard: true, secure: true, supportFetchAPI: true } },
]);

// No HTTP cache and no spellchecker, on every platform (docs/privacy.md). The switch only works before app ready.
app.commandLine.appendSwitch("disable-http-cache");
// On Windows and Linux Chromium loads every listed dictionary as a session is made, downloading a missing one from
// Google, whether the checker is on or not. So the list is emptied here, in the same task, before that download can
// start. The list call does nothing on macOS (no downloads there); the second call turns the checker off.
app.on("session-created", (s) => {
  s.setSpellCheckerLanguages([]);
  s.setSpellCheckerEnabled(false);
});

const ID = /^[0-9a-f]{64}$/;
const picked = new Map<string, string>(); // document id -> the PDF the user chose; main only
// SHIORI_PICK replaces the picker in dev checks only; a packaged app ignores it (D-84).
const PICK = app.isPackaged ? undefined : process.env.SHIORI_PICK;
// SHIORI_EXPORT_DIR=<dir> makes the export write there instead of opening the save dialog; dev only, like SHIORI_PICK.
const EXPORT_DIR = app.isPackaged ? undefined : process.env.SHIORI_EXPORT_DIR;
// SHIORI_HLCHECK=<dir> (with SHIORI_PICK) runs the highlight check in hlcheck.ts; dev only, like SHIORI_SHOT.
const HLCHECK = app.isPackaged ? undefined : process.env.SHIORI_HLCHECK;

// One backend for the session: llama-server (when it and a model are found, D-99) and the sidecar.
// Started on the first Add document, restarted when the user picks another model, stopped when the app quits.
type Backend = { state: "starting" | "ready" | "failed"; model: boolean; modelId: string | null; modelFile: string | null; note: string | null; error: string | null };
let backend: Backend | null = null;
const jobs = new Map<string, { posted: boolean; error: string | null; cancelled: boolean; finished: boolean; docType?: string }>();
const busy = () => [...jobs.values()].some((j) => !j.finished && !j.cancelled);

// Where model files are looked for: the repo's models/ in dev, the user data folder when packaged.
// SHIORI_MODELS_DIR=<dir> replaces that folder in dev runs only (ignored when packaged), so a download can be tried in an empty one.
const MODELS_DIR = app.isPackaged ? undefined : process.env.SHIORI_MODELS_DIR;
const here = () => {
  const dirs = MODELS_DIR ? [MODELS_DIR] : modelDirs(app.isPackaged, path.join(__dirname, "..", ".."), app.getPath("userData"));
  const found = discover(realWhere(bundledLlama({ isPackaged: app.isPackaged, platform: process.platform, resourcesPath: process.resourcesPath, userData: app.getPath("userData"), repoRoot: "" })), dirs, app.isPackaged ? "models/ in the app's user data folder" : "models/ in the repo", REGISTRY);
  // Models the user chose where they already were (P-042, D-146): used from there while the file is as it was checked.
  const inPlace = withInPlace(found.installed, readStore(app.getPath("userData")));
  return { found: { ...found, installed: inPlace.installed }, dirs, moved: inPlace.lost };
};
const customEntry = (file: string): ModelEntry => {
  const size = (() => { try { return userFile("model_stat", () => fs.statSync(file).size); } catch { return 0; } })();
  const nr = "not yet recorded";
  return { id: CUSTOM_ID, name: path.basename(file), file: path.basename(file), parameters: nr, quantization: nr, sizeBytes: size, license: nr, minRamGb: 0, recommendedRamGb: 0, platformNotes: [], bestFor: "Set with SHIORI_MODEL", rank: 99, url: "", sha256: "", measured: [] };
};

const layout = (): Layout => ({ isPackaged: app.isPackaged, platform: process.platform, resourcesPath: process.resourcesPath, userData: app.getPath("userData"), repoRoot: path.join(__dirname, "..", "..") });
// Where the OCR files are, or "no_ascii_folder" (paths.ts, D-145). Same answer all session.
const ocrTarget = () => ocrDir(layout(), process.env);

// Records the job and posts the file to the sidecar once the backend is up. Used by Add document and by the retry after OCR
// was installed (the same bytes make a new sidecar job, because the first one failed).
function submit(doc_id: string, file: string, b: Backend): void {
  jobs.set(doc_id, { posted: false, error: null, cancelled: false, finished: false });
  void (async () => {
    while (b.state === "starting") await new Promise((r) => setTimeout(r, 200));
    const job = jobs.get(doc_id);
    if (!job || job.cancelled || b.state === "failed") return;
    try {
      await sidecar.call("POST", "/documents", { path: file });
      job.posted = true;
      if (job.cancelled) await sidecar.call("POST", `/documents/${doc_id}/cancel`); // cancelled while the post was in flight
    } catch (err) {
      job.error = (err as Error).message;
    }
  })();
}

function ensureBackend(choice: string | null, found: Found): Backend {
  if (backend && backend.modelId === choice) return backend;
  const previous = backend;
  const b: Backend = { state: "starting", model: false, modelId: choice, modelFile: null, note: null, error: null };
  backend = b;
  if (previous) jobs.clear(); // a new sidecar does not know the old documents; nothing of the old model is reused
  void (async () => {
    if (previous) {
      sidecar.stop(); // only processes this app started
      await llama.stopAndWait();
    }
    const file = choice === CUSTOM_ID ? found.custom : choice ? found.installed[choice] : undefined;
    let l: llama.Llama | null = null;
    if (!found.binary || !file) b.note = "Model not set up";
    else {
      b.model = true;
      b.modelFile = choice === CUSTOM_ID ? path.basename(file) : (REGISTRY.find((m) => m.id === choice)?.file ?? path.basename(file)); // the pinned name, also for a file used in place
      try {
        l = await llama.start({ binary: found.binary, model: file });
      } catch (e) {
        b.model = false;
        b.note = `Model failed to start (${(e as Error).message})`; // a short code, no path
      }
    }
    try {
      const ocr = ocrTarget();
      await sidecar.start(l, ocr === "no_ascii_folder" ? {} : { SHIORI_NDLOCR_DIR: ocr }); // the folder is named before OCR is installed: the sidecar looks when a scan needs it
      b.state = "ready";
    } catch (e) {
      llama.stop();
      b.state = "failed";
      b.error = (e as Error).message;
    }
  })();
  return b;
}

// Saved documents (storage_design.md, D-121). The service holds the rules; main gives it safeStorage, the settings file,
// the confirm dialog and its own maps. Nothing is read, and no keyring is asked, until it is used.
const storage = createStorage({
  base: storageBase(process.platform, process.env, app.getPath("userData")),
  platform: process.platform,
  safe: safeStorage,
  settings: { read: readSaveDocuments, write: writeSaveDocuments },
  appVersion: app.getVersion(),
  confirm: async (message, detail) => {
    const opts = { type: "warning" as const, buttons: ["Cancel", "Delete"], defaultId: 0, cancelId: 0, message, detail };
    const win = BrowserWindow.getAllWindows()[0];
    const r = win ? await dialog.showMessageBox(win, opts) : await dialog.showMessageBox(opts);
    return r.response === 1;
  },
  forget: (ids) => {
    for (const id of ids) {
      picked.delete(id);
      jobs.delete(id);
    }
  },
});

// The user's own file while it can be read, else the stored copy. Never cached.
function serveDocument(id: string): Response {
  const file = picked.get(id);
  let bytes: Buffer | null = null;
  if (file) {
    try {
      bytes = userFile("pdf_read", () => fs.readFileSync(file));
    } catch {
      // gone or unreadable; userFile logged the type
    }
  }
  bytes ??= storage.source(id);
  if (!bytes) return new Response("not found", { status: 404 });
  return new Response(new Uint8Array(bytes), { headers: { "content-type": "application/pdf", "cache-control": "no-store" } });
}

function serve(request: Request): Response {
  const rel = decodeURIComponent(new URL(request.url).pathname);
  // A PDF is served by its document id, never by path (nothing is copied into dist).
  const doc = /^\/doc\/([0-9a-f]{64})\.pdf$/.exec(rel);
  if (doc) return serveDocument(doc[1] as string);
  const file = path.normalize(path.join(DIST, rel === "/" ? "index.html" : rel));
  if (!file.startsWith(DIST + path.sep) || !fs.existsSync(file)) return new Response("not found", { status: 404 });
  const type = MIME[path.extname(file)] ?? "application/octet-stream";
  return new Response(new Uint8Array(fs.readFileSync(file)), { headers: { "content-type": type } });
}

// Dev checks only (off in a packaged app, like SHIORI_SHOT): SHIORI_SHOT_SIZE=640x860 sets the window size.
const devSize = (app.isPackaged ? undefined : process.env.SHIORI_SHOT_SIZE)?.split("x").map(Number) as [number, number] | undefined;

async function createWindow(): Promise<void> {
  // Dev check only: SHIORI_SHOT=<png> clicks chip number SHIORI_CHIP (default 0), saves the window, quits.
  const shot = app.isPackaged ? undefined : process.env.SHIORI_SHOT;
  const win = new BrowserWindow({
    width: devSize?.[0] ?? 1280,
    height: devSize?.[1] ?? 860,
    show: !shot && !HLCHECK,
    titleBarStyle: "hiddenInset",
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
      webSecurity: true,
      spellcheck: false,
    },
  });
  win.webContents.setWindowOpenHandler(() => ({ action: "deny" }));
  win.webContents.on("will-navigate", (e) => e.preventDefault());
  await win.loadURL("shiori://app/");
  if (HLCHECK && PICK) void runHighlightCheck(win, HLCHECK, PICK, (id) => sidecar.call("GET", `/documents/${id}/fields`));

  // Two more dev checks, off in a packaged app like SHIORI_PICK and SHIORI_SHOT:
  // SHIORI_SHOT_STAGE=extract (or a comma list) also saves <shot>-extract.png when the Processing screen first reaches that stage;
  // SHIORI_SHOT_OPEN=<field label or id> waits until the translation queue is empty (or 400 s), saves <shot>-list.png,
  // opens that field and then saves the usual shot.
  const shotStage = app.isPackaged ? undefined : process.env.SHIORI_SHOT_STAGE;
  const shotOpen = app.isPackaged ? undefined : process.env.SHIORI_SHOT_OPEN;
  // SHIORI_SHOT_WHEN="label::<js expression>|||label2::<expr>": saves <shot>-<label>.png the first time each expression is
  // true in the page, in order, logs a layout and animation probe, then quits (or, with SHIORI_SHOT_STAGE too, goes on to the end). SHIORI_SHOT_CANCEL=<seconds>: clicks Cancel that many seconds after the
  // first "Now reading" card shows, logs how long the Library takes to come back, saves <shot>-cancelled.png, waits 25 s, quits.
  // SHIORI_SHOT_MEDIA=reduce emulates prefers-reduced-motion.
  const shotWhen = app.isPackaged ? undefined : process.env.SHIORI_SHOT_WHEN;
  const shotCancel = app.isPackaged ? undefined : process.env.SHIORI_SHOT_CANCEL;
  const shotMedia = app.isPackaged ? undefined : process.env.SHIORI_SHOT_MEDIA;
  if (shot) {
    win.webContents.on("console-message", (e) => console.log("renderer:", e.message));
    setTimeout(() => { console.log("shot timeout"); void win.webContents.executeJavaScript(`document.body.innerText.slice(0,300) + " canvases=" + document.querySelectorAll("canvas").length`).then((t) => { console.log(t); app.exit(1); }); }, PICK ? 900000 : 30000);
    if (shotMedia === "reduce") {
      win.webContents.debugger.attach("1.3");
      await win.webContents.debugger.sendCommand("Emulation.setEmulatedMedia", { features: [{ name: "prefers-reduced-motion", value: "reduce" }] });
    }
    if (PICK) {
      // With SHIORI_PICK also set: click "Add document", log the stage shown on the Processing screen each time it changes.
      await win.webContents.executeJavaScript(
        `new Promise(r => { const t = setInterval(() => { const b = [...document.querySelectorAll("button")].find(x => x.textContent === "Add document"); if (b) { clearInterval(t); b.click(); r(); } }, 100); }); ` +
          `window.__seen = []; setInterval(() => { const m = document.querySelector(".stepper .step.active"); ` +
          `const t = m && m.textContent; if (t && window.__seen.at(-1) !== t) { window.__seen.push(t); console.log("screen: " + t); } }, 20);`,
      );
    }
    // A comma list works too (loading_model,extract,done): one shot per stage, each saved the first time it shows.
    for (const stg of shotStage?.split(",") ?? []) {
      const png = shot.replace(/(\.png)?$/, "-" + stg + ".png");
      const t = setInterval(() => {
        void win.webContents.executeJavaScript(`document.querySelector(".stepper")?.dataset.stage`).then(async (st) => {
          if (st !== stg) return;
          clearInterval(t);
          fs.writeFileSync(png, (await win.webContents.capturePage()).toPNG());
          console.log("stage shot saved: " + stg);
        });
      }, 300);
    }
    const waitFor = (expr: string) =>
      win.webContents.executeJavaScript(`new Promise(r => { const t = setInterval(() => { if (${expr}) { clearInterval(t); r(true); } }, 200); })`);
    const probe = `JSON.stringify({ width: innerWidth, columns: getComputedStyle(document.querySelector(".processing")).gridTemplateColumns, ` +
      `reducedMotion: matchMedia("(prefers-reduced-motion: reduce)").matches, evAnimation: document.querySelector(".ev:not(.scan)") && getComputedStyle(document.querySelector(".ev:not(.scan)")).animationName, ` +
      `skeletonAnimation: document.querySelector(".sk") && getComputedStyle(document.querySelector(".sk")).animationName, ` +
      `nameLines: document.querySelector(".pname") && Math.round(document.querySelector(".pname").getBoundingClientRect().height / parseFloat(getComputedStyle(document.querySelector(".pname")).lineHeight)), ` +
      `cards: [...document.querySelectorAll(".evlist > .ev")].map(c => c.className + ":" + (c.dataset.field ?? "")), pageScrollsSideways: document.documentElement.scrollWidth > innerWidth })`;
    for (const item of shotWhen ? shotWhen.split("|||") : []) {
      const [label, expr] = item.split("::") as [string, string];
      await waitFor(expr);
      await new Promise((r) => setTimeout(r, 600)); // let the card finish arriving
      fs.writeFileSync(shot.replace(/(\.png)?$/, "-" + label + ".png"), (await win.webContents.capturePage()).toPNG());
      console.log("when shot saved: " + label + " " + (await win.webContents.executeJavaScript(probe)));
    }
    if (shotWhen && !shotStage) return app.quit(); // quit, not exit: will-quit stops the llama-server and the sidecar; with SHIORI_SHOT_STAGE too the run goes on to the end
    if (shotCancel) {
      await waitFor(`document.querySelector(".ev.read.now")`);
      await new Promise((r) => setTimeout(r, (Number(shotCancel) || 0) * 1000)); // SHIORI_SHOT_CANCEL=<seconds to wait into the model call>
      const t0 = Date.now();
      console.log("cancel: clicking, screen shows: " + (await win.webContents.executeJavaScript(`document.querySelector(".stepper .step.active")?.textContent`)));
      await win.webContents.executeJavaScript(`[...document.querySelectorAll("button")].find((b) => b.textContent === "Cancel")?.click()`);
      await new Promise((r) => setTimeout(r, 1000));
      console.log("cancel: 1 s later the button says: " + (await win.webContents.executeJavaScript(`[...document.querySelectorAll(".pfoot button")].map((b) => b.textContent).join()`)));
      await waitFor(`[...document.querySelectorAll("button")].some((b) => b.textContent === "Add document")`);
      console.log(`cancel: Library is back after ${((Date.now() - t0) / 1000).toFixed(1)} s`);
      fs.writeFileSync(shot.replace(/(\.png)?$/, "-cancelled.png"), (await win.webContents.capturePage()).toPNG());
      await new Promise((r) => setTimeout(r, 25000));
      console.log("cancel: 25 s later the screen shows: " + (await win.webContents.executeJavaScript(`document.body.innerText.slice(0, 120).replace(/\\n/g, " | ")`)));
      return app.quit();
    }
    const chip = Number(process.env.SHIORI_CHIP ?? 0);
    await win.webContents.executeJavaScript(
      `new Promise(r => { const t = setInterval(() => { const c = document.querySelectorAll(".chip"); ` +
        `if ((c.length || ${!!PICK}) && document.querySelectorAll("canvas").length) { clearInterval(t); c[${chip}]?.click(); ` +
        `console.log("rows: " + document.querySelectorAll(".field").length + " | " + [...document.querySelectorAll(".counts button")].map(b => b.textContent).join(" / ") + " pills: " + document.querySelectorAll(".pill").length); setTimeout(r, 1500); } }, 200); })`,
    );
    if (shotOpen) {
      // Wait for "English: n of m sentences" to appear and then go (a finished queue shows nothing), at most 400 s.
      await win.webContents.executeJavaScript(
        `new Promise(r => { const t0 = Date.now(); let seen = false; const t = setInterval(() => { const on = document.body.innerText.includes("English: "); seen = seen || on; ` +
          `if ((seen && !on) || (!seen && Date.now() - t0 > 20000) || Date.now() - t0 > 400000) { clearInterval(t); r(); } }, 1000); })`,
      );
      fs.writeFileSync(shot.replace(/(\.png)?$/, "-list.png"), (await win.webContents.capturePage()).toPNG());
      const want = JSON.stringify(shotOpen.toLowerCase().replace(/_/g, " "));
      await win.webContents.executeJavaScript(
        `(() => { const h = [...document.querySelectorAll(".fhead")].find(x => x.querySelector(".flabel")?.textContent.toLowerCase() === ${want}); ` +
          `console.log("open: " + (h ? "found" : "no such field")); h?.click(); setTimeout(() => h?.scrollIntoView({ block: "start" }), 100); })()`,
      );
      await new Promise((r) => setTimeout(r, 1500));
    }
    fs.writeFileSync(shot, (await win.webContents.capturePage()).toPNG());
    app.quit();
  }
}

// Only our own window's page may use the bridge.
const own = (e: IpcMainInvokeEvent) => {
  if (!e.senderFrame?.url.startsWith("shiori://app/")) throw new Error("ipc_sender_refused");
};
const docId = (id: unknown): string => {
  if (typeof id !== "string" || !ID.test(id)) throw new Error("bad_doc_id");
  return id;
};

// The model download (D-100): the only network use in the app. Partial files live in the user data folder; a verified
// model is moved into the first models folder. The renderer can only name a registry id.
let downloader: ReturnType<typeof createDownloader> | null = null;
const dl = () => (downloader ??= createDownloader({ registry: REGISTRY, modelsDir: here().dirs[0] as string, tempDir: path.join(app.getPath("userData"), "downloads") }));

// The OCR download (D-145): the same transfer and checks as a model, for the one pinned pack. The renderer sends nothing
// to start it. The verified archive is unpacked into the OCR folder and then deleted.
let ocrDownloader: ReturnType<typeof createDownloader> | null = null;
const ocrDl = () =>
  (ocrDownloader ??= createDownloader({
    registry: [OCR_PACK],
    tempDir: path.join(app.getPath("userData"), "downloads"),
    install: async (_m, file) => {
      const dir = ocrTarget();
      if (dir === "no_ascii_folder") throw new Error("no_folder");
      await installPack(file, dir, OCR_PACK);
    },
    installed: () => {
      const dir = ocrTarget();
      return dir !== "no_ascii_folder" && ocrInstalled(dir, OCR_PACK);
    },
  }));

// "Find models on this computer" (D-115): local reads only, started by a click. Matches stay in memory; the renderer only names an index.
const scanner = createScanner({ catalog: REGISTRY, modelsDir: () => here().dirs[0] as string });

const calendar = savedCalendar((f) => shell.openPath(f));

function registerIpc(): void {
  // Asks the user for a PDF (native picker), posts its path to the sidecar, returns the id.
  // SHIORI_PICK=<pdf> stands in for the picker in dev checks (like SHIORI_SHOT); the renderer cannot set it.
  ipcMain.handle("shiori:start", async (e, modelId: unknown) => {
    own(e);
    const { found } = here();
    const rec = recommend(systemFacts());
    let choice: string | null;
    if (modelId === undefined || modelId === null) choice = defaultChoice(found, rec, REGISTRY);
    else if (typeof modelId === "string" && (found.installed[modelId] || (modelId === CUSTOM_ID && found.custom))) choice = modelId;
    else throw new Error("model_not_installed");
    // Switching stops the llama-server this app started, so it waits until nothing is processing.
    if (backend && backend.modelId !== choice && busy()) return { error: "busy" as const };
    let file = PICK;
    if (!file) {
      const win = BrowserWindow.fromWebContents(e.sender);
      const opts = { properties: ["openFile" as const], filters: [{ name: "Tender notice (PDF or saved HTML)", extensions: ["pdf", "html", "htm"] }] };
      const r = win ? await dialog.showOpenDialog(win, opts) : await dialog.showOpenDialog(opts);
      file = r.canceled ? undefined : r.filePaths[0];
    }
    if (!file) return null;
    // The id is the file's SHA-256, the same one the sidecar makes, so the screen can start
    // before the model and the sidecar are up.
    const doc_id = createHash("sha256").update(userFile("pdf_hash_read", () => fs.readFileSync(file))).digest("hex");
    picked.set(doc_id, file);
    const b = ensureBackend(choice, found); // before submit: a model switch clears the old jobs
    submit(doc_id, file, b);
    return { doc_id, name: path.basename(file) };
  });
  // `since` is the event cursor from the last call (D-90); the sidecar returns only newer events.
  ipcMain.handle("shiori:status", async (e, id: unknown, since: unknown) => {
    own(e);
    const doc = docId(id);
    const cursor = typeof since === "number" && Number.isInteger(since) && since >= 0 ? since : 0;
    const job = jobs.get(doc);
    if (!job) throw new Error("unknown_document");
    // No backend means the sidecar died (it is only cleared then); the next Add document starts a new one.
    if (!backend) return { doc_id: doc, pages: null, detail: null, stage: "failed", error: "sidecar_exited", events: [], cursor };
    const b = backend;
    // The model's file name and registry id, as the backend was started with them. Nothing else about the model is known here.
    const model = b.model ? b.modelFile : null;
    const base = { doc_id: doc, pages: null, detail: b.note, error: null, model, model_id: b.model ? b.modelId : null, events: [], cursor };
    const fin = <T extends { stage: string }>(r: T): T => {
      if (r.stage === "done" || r.stage === "failed" || r.stage === "cancelled") job.finished = true;
      return r;
    };
    if (job.cancelled && !job.posted) return fin({ ...base, stage: "cancelled" });
    if (b.state === "starting") return { ...base, stage: b.model ? "loading_model" : "queued" };
    if (b.state === "failed" || job.error) return fin({ ...base, stage: "failed", error: b.error ?? job.error });
    if (!job.posted) return { ...base, stage: "queued" };
    const s = await sidecar.call<{ stage: string; detail: string | null; doc_type?: string }>("GET", `/documents/${doc}/status?since=${cursor}`);
    job.docType = s.doc_type; // stored with the result
    const running = s.stage !== "done" && s.stage !== "failed" && s.stage !== "cancelled";
    return fin({ ...s, model, model_id: base.model_id, detail: s.detail ?? (running ? b.note : null) });
  });
  // Cancel (D-90): a flag. Before the post it stops the post; after it the sidecar stops at its next stage or model call.
  ipcMain.handle("shiori:cancel", async (e, id: unknown) => {
    own(e);
    const doc = docId(id);
    const job = jobs.get(doc);
    if (!job) throw new Error("unknown_document");
    job.cancelled = true;
    if (job.posted) await sidecar.call("POST", `/documents/${doc}/cancel`);
  });
  // The translation queue (D-85, D-88): `ids` are the sentences of the field just opened, moved to the front; an empty
  // list is a plain poll. Returns what is ready and the counts. Never throws for "no model". A saved result with no job
  // is answered from the store.
  ipcMain.handle("shiori:translate", (e, id: unknown, ids: unknown, modelId: unknown) => {
    own(e);
    const doc = docId(id);
    const live = jobs.has(doc)
      ? { modelId: backend?.model ? backend.modelId : null, ask: (front: string[]) => sidecar.call<Queue>("POST", `/documents/${doc}/translate`, { ids: front }) }
      : null;
    return storage.translate(doc, ids, modelId, live);
  });
  // Export (D-98): the renderer builds the text (src/export.ts); main only asks where to save it and writes it.
  // Returns false when the user cancels. Nothing is opened afterwards, and the path and text are never logged.
  ipcMain.handle("shiori:save", async (e, kind: unknown, name: unknown, content: unknown): Promise<boolean> => {
    own(e);
    if (kind !== "csv" && kind !== "ics") throw new Error("bad_export_kind");
    if (typeof name !== "string" || typeof content !== "string" || content.length > 5_000_000) throw new Error("bad_export");
    const safe = path.basename(name).replace(/[\\/:*?"<>|\u0000-\u001f]/g, "_") || `export.${kind}`;
    let file: string | undefined;
    if (EXPORT_DIR) file = path.join(EXPORT_DIR, safe);
    else {
      const win = BrowserWindow.fromWebContents(e.sender);
      const opts = { defaultPath: safe, filters: [kind === "csv" ? { name: "CSV", extensions: ["csv"] } : { name: "Calendar", extensions: ["ics"] }] };
      const r = win ? await dialog.showSaveDialog(win, opts) : await dialog.showSaveDialog(opts);
      file = r.canceled ? undefined : r.filePath;
    }
    if (!file) return false;
    userFile("export_write", () => fs.writeFileSync(file, content, "utf8")); // the BOM is U+FEFF in the string and becomes EF BB BF
    calendar.remember(file, kind);
    return true;
  });
  // Open in Calendar (D-98): no arguments. Opens the .ics this session saved, with the default app, and nothing else.
  ipcMain.handle("shiori:open-calendar", async (e): Promise<boolean> => {
    own(e);
    return calendar.openLast();
  });
  // The picker's data (D-99): the registry with what is installed, this machine's recommendation, the default, and
  // what is missing. Local file checks and os facts only. skipPicker is the dev-check path (SHIORI_PICK).
  ipcMain.handle("shiori:models", (e) => {
    own(e);
    const { found, moved } = here();
    const rec = recommend(systemFacts());
    const models = REGISTRY.map((m) => ({ ...m, installed: !!found.installed[m.id] }));
    if (found.custom) models.push({ ...customEntry(found.custom), installed: true });
    return { models, moved, recommended: rec, default: defaultChoice(found, rec, REGISTRY), running: backend?.model ? backend.modelId : null, binaryFound: !!found.binary, expected: found.expected, skipPicker: !!PICK };
  });
  // Download (D-100): one click in the Setup screen. The argument is a registry id and nothing else; the URL is the registry's.
  // Returns at once; progress comes from shiori:download-status. A bad id, a model with no url or a second download throws.
  ipcMain.handle("shiori:download", (e, id: unknown) => {
    own(e);
    void dl().start(id);
  });
  ipcMain.handle("shiori:download-status", (e) => {
    own(e);
    return dl().status();
  });
  // "Choose a model file from disk": main shows the picker; the file is used where it is (D-146), and only when its SHA-256 is a registry entry's.
  ipcMain.handle("shiori:import-model", async (e) => {
    own(e);
    const win = BrowserWindow.fromWebContents(e.sender);
    const opts = { properties: ["openFile" as const], filters: [{ name: "Model", extensions: ["gguf"] }] };
    const r = win ? await dialog.showOpenDialog(win, opts) : await dialog.showOpenDialog(opts);
    const file = r.canceled ? undefined : r.filePaths[0];
    return file ? registerInPlace({ file, catalog: REGISTRY, base: app.getPath("userData"), hash: sha256File, requireGguf: true }) : null;
  });
  // Scan (D-115): "computer" = the known folders only; "folder" = one folder the user picks in a native dialog (main shows it).
  ipcMain.handle("shiori:scan", async (e, kind: unknown): Promise<boolean> => {
    own(e);
    if (kind === "computer") scanner.start(knownRoots(os.homedir(), here().dirs));
    else if (kind === "folder") {
      const win = BrowserWindow.fromWebContents(e.sender);
      const opts = { properties: ["openDirectory" as const] };
      const r = win ? await dialog.showOpenDialog(win, opts) : await dialog.showOpenDialog(opts);
      const dir = r.canceled ? undefined : r.filePaths[0];
      if (!dir) return false;
      scanner.start([dir]);
    } else throw new Error("bad_scan_kind");
    return true;
  });
  ipcMain.handle("shiori:scan-status", (e) => {
    own(e);
    return scanner.status();
  });
  ipcMain.handle("shiori:scan-cancel", (e) => {
    own(e);
    scanner.cancel();
  });
  // "Use this one" (D-146): the file is used where it is. Its SHA-256 is read once here; only its path, size and modified time are
  // kept (models-in-place.json in the user data folder). A match already in the models folder needs nothing. No copy is made.
  ipcMain.handle("shiori:scan-use", async (e, index: unknown): Promise<UseResult> => {
    own(e);
    const file = scanner.fileOf(index);
    if (!file) return { ok: false, reason: "gone" };
    return registerInPlace({ file, catalog: REGISTRY, base: app.getPath("userData"), hash: sha256File });
  });
  // OCR for scanned PDFs (D-145). What the screens show: whether it is installed, whether this computer has a folder it can go
  // in, what the download is (size, host, SHA-256, licence) and where it stands. No path leaves main.
  ipcMain.handle("shiori:ocr", (e): OcrInfo => {
    own(e);
    const dir = ocrTarget();
    return {
      installed: dir !== "no_ascii_folder" && ocrInstalled(dir, OCR_PACK),
      available: dir !== "no_ascii_folder",
      name: OCR_PACK.name,
      sizeBytes: OCR_PACK.sizeBytes,
      host: new URL(OCR_PACK.url).host,
      sha256: OCR_PACK.sha256,
      license: OCR_PACK.license,
      credit: OCR_PACK.credit,
      download: ocrDl().status(),
    };
  });
  // Starts the OCR download. No argument: there is one pack. A second click while one runs, or when it is installed, throws.
  ipcMain.handle("shiori:ocr-download", (e) => {
    own(e);
    if (ocrTarget() === "no_ascii_folder") throw new Error("ocr_no_folder");
    void ocrDl().start(OCR_PACK.id);
  });
  // After OCR was installed: process the same document again. Only a document this session picked and that finished (failed).
  // With a field it asks that one model call again instead (P-052): true when the sidecar answered, false when there is no
  // job or model for the document any more (a result opened from the Library). The renderer then reads the new result.
  ipcMain.handle("shiori:retry", async (e, id: unknown, field?: unknown): Promise<boolean> => {
    own(e);
    const doc = docId(id);
    if (field !== undefined) {
      if (typeof field !== "string" || !/^[a-z_]{1,40}$/.test(field)) throw new Error("bad_field");
      if (!jobs.has(doc) || !backend?.model) return false;
      try {
        await sidecar.call("POST", `/documents/${doc}/retry`, { field });
        return true;
      } catch {
        return false;
      }
    }
    const file = picked.get(doc);
    const job = jobs.get(doc);
    if (!file || !job?.finished || !backend) return false;
    submit(doc, file, backend);
    return true;
  });
  // The finished result. Main keeps it, saves it if the answer is yes, and says so in `saved`.
  ipcMain.handle("shiori:fields", (e, id: unknown) => {
    own(e);
    const doc = docId(id);
    const job = jobs.get(doc);
    const info = job ? { modelId: backend?.model ? backend.modelId : null, docType: job.docType, sourcePath: picked.get(doc) } : null;
    return storage.fields(doc, info, () => sidecar.call<Result>("GET", `/documents/${doc}/fields`));
  });
  // Saved documents (storage_design.md section 5). The service checks every argument.
  ipcMain.handle("shiori:documents", (e) => {
    own(e);
    return storage.listDocuments();
  });
  ipcMain.handle("shiori:storage", (e) => {
    own(e);
    return storage.getStorage();
  });
  ipcMain.handle("shiori:set-keep", (e, keep: unknown) => {
    own(e);
    return storage.setKeepDocuments(keep);
  });
  ipcMain.handle("shiori:delete", (e, id: unknown) => {
    own(e);
    return storage.deleteDocument(id);
  });
  ipcMain.handle("shiori:delete-all", (e) => {
    own(e);
    return storage.deleteAllDocuments();
  });
  // The user's confirms of a list answer or a deadline event (P-052): kept beside the result, which stays as it was.
  ipcMain.handle("shiori:confirm", (e, id: unknown, modelId: unknown, keys: unknown, reviews: unknown) => {
    own(e);
    return storage.setConfirmed(id, modelId, keys, reviews);
  });
}

// One copy at a time, so two can never write the store at once (storage_design.md section 2). A second copy quits, and
// the first one comes to the front.
const primary = app.requestSingleInstanceLock();
if (!primary) {
  console.error("second_instance: quitting");
  app.quit();
}
app.on("second-instance", () => {
  const win = BrowserWindow.getAllWindows()[0];
  if (!win) return;
  if (win.isMinimized()) win.restore();
  win.show();
  app.focus({ steal: true }); // macOS needs this to bring another app's window forward
  win.focus();
});

const filter = requestFilter();
void app.whenReady().then(() => {
  if (!primary) return; // quit() is not immediate: start nothing in the second copy
  storage.open(); // startup cleanup, before anything can save
  registerIpc();
  protocol.handle("shiori", serve);
  // Belt and braces next to the CSP: nothing a page asks for but shiori:// (and devtools, data, blob) goes out. Blocked
  // requests are counted, never listed. The download is main-process code, outside this filter (D-100).
  session.defaultSession.webRequest.onBeforeRequest(filter.onBeforeRequest);
  session.defaultSession.setPermissionRequestHandler((_wc, _p, cb) => cb(false));
  void createWindow();
});
app.on("window-all-closed", () => app.quit());
// The sidecar ends with the app: quit, Ctrl+C in the terminal, or a terminate.
app.on("will-quit", () => console.log(`renderer requests blocked: ${filter.blockedCount()}`));
const stopAll = () => {
  sidecar.stop();
  llama.stop();
};
sidecar.onDeath(() => {
  llama.stop(); // no llama-server without the sidecar it serves
  backend = null; // the next Add document starts both again
});
app.on("will-quit", stopAll);
process.on("exit", stopAll);
for (const sig of ["SIGINT", "SIGTERM"] as const) process.on(sig, () => app.quit());
