// Launch trailer for Shiori, built only from real app screenshots (public/shots/app/).
// Open /trailer/ in the dev server to watch it; render.cjs seeks it frame by frame and saves an mp4.
import "@fontsource-variable/literata/wght.css";
import { gsap } from "gsap";

const W = 1500, H = 781; // the window's view, same shape as the cropped screenshots (2880x1500)
const $ = (s) => document.querySelector(s);
const img = (k) => $(`#cam img[data-k="${k}"]`);
const render = location.search.includes("render");

// Fit the 1920x1080 stage into the window.
const box = $("#fit");
const fit = () => box.style.transform = `translate(-50%, -50%) scale(${Math.min(innerWidth / 1920, innerHeight / 1080)})`;
addEventListener("resize", fit); fit();

// Places on the screenshots, as fractions of the image: [x, y, w, h]. Measured by eye on the 2880x1800 captures.
const F = {
  readingCards: [0.16, 0.08, 0.68, 0.66],
  counts: [0.0, 0.0, 0.40, 0.42],
  pdfBox: [0.49, 0.50, 0.34, 0.08],
  ring: [0.495, 0.528, 0.33, 0.036],
  fieldCard: [0.01, 0.34, 0.38, 0.30],
  deadlineRows: [0.0, 0.07, 0.38, 0.27],
};
// Camera: move the screenshot so rect r fills about 85% of the view.
function cam(r, extra = 0.85) {
  const [x, y, w, h] = r;
  const s = Math.max(1, extra * Math.min(1 / w, 1 / h));
  let tx = W / 2 - (x + w / 2) * W * s, ty = H / 2 - (y + h / 2) * H * s;
  tx = gsap.utils.clamp(W - W * s, 0, tx); ty = gsap.utils.clamp(H - H * s, 0, ty);
  return { x: tx, y: ty, scale: s };
}
const ringAt = (r) => ({ left: r[0] * W - 8, top: r[1] * H - 8, width: r[2] * W + 16, height: r[3] * H + 16 });

// Split captions into words so they can come in one by one.
document.querySelectorAll(".cap").forEach((c) => {
  const small = c.querySelector("small"); small?.remove();
  c.innerHTML = c.textContent.trim().split(" ").map((w) => `<span class="w">${w}</span>`).join(" ");
  if (small) c.append(small);
});
const words = (id) => `#${id} .w`;
const capIn = (id) => gsap.timeline()
  .fromTo(words(id), { opacity: 0, y: 40, filter: "blur(14px)" }, { opacity: 1, y: 0, filter: "blur(0px)", stagger: 0.05, duration: 0.7, ease: "power3.out" })
  .fromTo(`#${id} small`, { opacity: 0 }, { opacity: 1, duration: 0.6 }, "-=0.2");
const capOut = (id) => gsap.to(`#${id}`, { opacity: 0, y: -30, filter: "blur(10px)", duration: 0.45, ease: "power2.in" });
const show = (k) => gsap.timeline().set("#cam img", { opacity: 0 }).set(img(k), { opacity: 1 });
const cross = (k, d = 0.6) => gsap.fromTo(img(k), { opacity: 0 }, { opacity: 1, duration: d, ease: "none" });

gsap.set([".cap .w", ".cap small", "#seal", "#end", "#win", "#pages div", "#word", "#credit"], { opacity: 0 });
gsap.set("#ribbon", { scaleY: 0 });

const tl = gsap.timeline({ paused: true, defaults: { ease: "power3.out" } });

// Beat grid of the soundtrack (music.m4a, 120 BPM). The drums come in at DROP, the moment the app window rises.
// Every scene change sits on a bar line, B(k); B(-2) is two bars before the drop.
const BEAT = 0.4992, DROP = 6.6;
const B = (k) => DROP + k * 4 * BEAT;

// 0: the bookmark
tl.fromTo("#kanji", { opacity: 0, scale: 1.5, filter: "blur(40px)" }, { opacity: 1, scale: 1, filter: "blur(0px)", duration: 1.4 }, 0.1)
  .to("#ribbon", { scaleY: 1, duration: 1.1, ease: "expo.out" }, B(-3))
  .fromTo("#word", { opacity: 0, y: 30 }, { opacity: 1, y: 0, duration: 0.9 }, B(-3) + 0.5)
  .to(["#kanji", "#word"], { opacity: 0, y: -80, filter: "blur(16px)", duration: 0.4, ease: "power2.in" }, B(-2) - 0.4)
  .to("#ribbon", { scaleY: 0.12, duration: 0.8, ease: "power2.inOut" }, B(-2) - 0.4);

// 1: the problem, a stack of real pages fanning out
tl.add(capIn("c1"), B(-2))
  .fromTo("#pages div", { opacity: 0, x: 500, y: 300, rotateY: -50, rotateZ: 12 }, {
    opacity: 1, x: (i) => (i - 2) * 90, y: (i) => Math.abs(i - 2) * 16, rotateY: -12, rotateZ: (i) => (i - 2) * 6, transformOrigin: "50% 100%",
    duration: 1.3, stagger: BEAT / 4, ease: "expo.out",
  }, B(-2))
  .to("#pages div", { y: "-=40", duration: 2.4, ease: "none" }, B(-2) + 1.4)
  .add(capOut("c1"), B(0) - 0.45)
  .to("#pages div", { opacity: 0, x: -300, scale: 0.6, rotateY: 30, duration: 0.45, stagger: 0.03, ease: "power2.in" }, B(0) - 0.5);

// 2: the drop, the app rises
tl.add(show("welcome"), B(0) - 0.05)
  .fromTo("#win", { opacity: 0, rotateX: 45, y: 400, scale: 0.7, transformPerspective: 2200 }, { opacity: 1, rotateX: 0, y: 0, scale: 0.86, duration: 1.2, ease: "expo.out" }, B(0))
  .add(capIn("c2"), B(0) + BEAT)
  .add(capOut("c2"), B(1) - 0.45);

// 3: processing, the model reading
tl.add(cross("reading", 0.4), B(1) - 0.2)
  .add(capIn("c3"), B(1))
  .to("#cam", { ...cam(F.readingCards, 0.95), duration: 1.8, ease: "power2.inOut" }, B(1) + BEAT)
  .add(cross("answers", 0.4), B(2) - 0.2)
  .add(capOut("c3"), B(3) - 0.45)
  .to("#cam", { x: 0, y: 0, scale: 1, duration: 0.45, ease: "power2.inOut" }, B(3) - 0.45);

// 4: fields with their status
tl.add(cross("fields", 0.4), B(3) - 0.2)
  .add(capIn("c4"), B(3))
  .to("#cam", { ...cam(F.counts, 0.9), duration: 1.5, ease: "power2.inOut" }, B(3) + 2 * BEAT)
  .add(capOut("c4"), B(5) - 0.45)
  .to("#cam", { x: 0, y: 0, scale: 1, duration: 0.45, ease: "power2.inOut" }, B(5) - 0.45);

// 5: the citation, the core idea; the red box lands on a downbeat
tl.add(cross("citation", 0.4), B(5) - 0.2)
  .add(capIn("c5"), B(5))
  .set("#ring", ringAt(F.ring), B(5))
  .to("#cam", { ...cam(F.pdfBox, 0.8), duration: 1.4, ease: "power2.inOut" }, B(5) + BEAT)
  .fromTo("#ring", { opacity: 0, scale: 1.4 }, { opacity: 1, scale: 1, duration: 0.35, ease: "back.out(2)" }, B(6))
  .to("#ring", { opacity: 0, duration: 0.25 }, B(7) - 0.25)
  .to("#cam", { ...cam(F.fieldCard, 0.8), duration: 1.1, ease: "power2.inOut" }, B(7))
  .add(capOut("c5"), B(8) - 0.45)
  .to("#cam", { x: 0, y: 0, scale: 1, duration: 0.45, ease: "power2.inOut" }, B(8) - 0.45);

// 6: deadlines
tl.add(cross("deadlines", 0.4), B(8) - 0.2)
  .add(capIn("c6"), B(8))
  .to("#cam", { ...cam(F.deadlineRows, 0.9), duration: 1.5, ease: "power2.inOut" }, B(8) + 2 * BEAT);

// 7: privacy, the hanko stamp lands on a downbeat
tl.add(capOut("c6"), B(10) - 0.6)
  .to("#win", { opacity: 0, scale: 0.6, y: 300, rotateX: 30, duration: 0.6, ease: "power2.in" }, B(10) - 0.6)
  .fromTo("#seal", { opacity: 0, scale: 3, rotate: -45 }, { opacity: 1, scale: 1, rotate: -8, duration: 0.45, ease: "expo.in" }, B(11) - 0.45)
  .to("#stage", { x: 6, duration: 0.04, yoyo: true, repeat: 5, ease: "none" }, B(11))
  .add(capIn("c7"), B(11) + BEAT / 2)
  .to(["#seal", "#c7"], { opacity: 0, filter: "blur(12px)", duration: 0.45, ease: "power2.in" }, B(12) - 0.45);

// 8: end card
tl.fromTo("#end > *", { opacity: 0, y: 40 }, { opacity: 1, y: 0, stagger: BEAT / 4, duration: 0.9 }, B(12))
  .set("#end", { opacity: 1 }, B(12))
  .to("#ribbon", { scaleY: 1, duration: 1, ease: "expo.out" }, B(12))
  .to("#credit", { opacity: 1, duration: 0.6 }, B(13))
  .set({}, {}, B(15)); // ends on a bar line, 36.6 s

// The renderer drives time itself: wait for images and fonts, then seek frame by frame.
window.__duration = tl.duration();
const bgs = [...document.querySelectorAll("#pages div")].map((d) => Object.assign(new Image(), { src: d.style.backgroundImage.slice(5, -2) }));
window.__ready = Promise.all([...document.images, ...bgs].map((i) => i.decode().catch(() => {})).concat(document.fonts.ready)).then(() => true);
window.__seek = (t) => { tl.seek(t, false); return new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(() => r(true)))); };
const at = new URLSearchParams(location.search).get("t"); // ?t=21.5 shows one frame, for checking
if (at) window.__ready.then(() => window.__seek(Number(at)));
else if (!render) window.__ready.then(() => { tl.play(); new Audio("./music.m4a").play().catch(() => {}); });
