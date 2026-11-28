// Renders the trailer to an mp4, frame by frame (smooth at any machine speed).
// Needs the website dev server running (npm run dev) and Electron from app/node_modules:
//   ../app/node_modules/.bin/electron trailer/render.cjs [url]
// Writes public/trailer.mp4 (1920x1080, 30 fps, with trailer/music.m4a as sound if present). Frames go to a temp folder and are deleted afterwards.
const { app, BrowserWindow } = require("electron");
const { execFileSync } = require("node:child_process");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");

const URL = process.argv.find((a) => a.startsWith("http")) || "http://localhost:5179/trailer/";
const FPS = 30;
const OUT = path.join(__dirname, "..", "public", "trailer.mp4");
const FRAMES = fs.mkdtempSync(path.join(os.tmpdir(), "shiori-trailer-"));

app.commandLine.appendSwitch("force-device-scale-factor", "1.5"); // 1280x720 window, 1920x1080 frames
app.whenReady().then(async () => {
  const win = new BrowserWindow({ width: 1280, height: 720, useContentSize: true, show: false, paintWhenInitiallyHidden: true, webPreferences: { backgroundThrottling: false } });
  await win.loadURL(URL + "?render");
  const timeout = new Promise((_, no) => setTimeout(() => no(new Error("page not ready after 60 s (did the dev server reload it?)")), 60000));
  await Promise.race([win.webContents.executeJavaScript("window.__ready"), timeout]);
  const n = Math.ceil((await win.webContents.executeJavaScript("window.__duration")) * FPS);
  for (let i = 0; i < n; i++) {
    await win.webContents.executeJavaScript(`window.__seek(${i / FPS})`);
    const png = (await win.webContents.capturePage()).toPNG();
    fs.writeFileSync(path.join(FRAMES, `${String(i).padStart(5, "0")}.png`), png);
    if (i % 150 === 0) console.log(`frame ${i} of ${n}`);
  }
  // Soundtrack: trailer/music.m4a (made by music.py, or any track you drop in under that name).
  const music = path.join(__dirname, "music.m4a");
  const audio = fs.existsSync(music) ? ["-i", music, "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "192k", "-shortest"] : [];
  execFileSync("ffmpeg", ["-loglevel", "error", "-y", "-framerate", String(FPS), "-i", path.join(FRAMES, "%05d.png"), ...audio,
    "-vf", "scale=1920:1080:flags=lanczos", "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", OUT]);
  fs.rmSync(FRAMES, { recursive: true, force: true });
  console.log("wrote " + OUT);
  app.quit();
}).catch((e) => {
  console.error("render failed: " + e.message); // e.g. the dev server reloaded the page mid-render
  fs.rmSync(FRAMES, { recursive: true, force: true });
  app.exit(1);
});
