import "./style.css";
import { gsap } from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

gsap.registerPlugin(ScrollTrigger);

const REPO = "yasharth-0910/Shiori";
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];

/* ---------- Always on: ribbon, nav, downloads, video ---------- */

const ribbon = $(".ribbon");
const nav = $(".nav");
function onScroll() {
  const max = document.documentElement.scrollHeight - innerHeight;
  const p = max > 0 ? scrollY / max : 0;
  ribbon.style.setProperty("--p", Math.max(0.04, p).toFixed(4));
  ribbon.classList.toggle("long", p > 0.08);
  nav.classList.toggle("scrolled", scrollY > 20);
}
addEventListener("scroll", onScroll, { passive: true });
onScroll();

const LABELS = { "mac-arm": "macOS (Apple Silicon)", "mac-intel": "macOS (Intel)", win: "Windows", linux: "Linux" };
function detectOS() {
  const ua = navigator.userAgent;
  const plat = (navigator.userAgentData?.platform || navigator.platform || "").toLowerCase();
  if (/android|iphone|ipad|ipod/i.test(ua) || navigator.userAgentData?.mobile) return null;
  if (plat.includes("mac")) return "mac-arm"; // ponytail: browsers hide Apple Silicon vs Intel; arm is the tested build, Intel is one card away
  if (plat.includes("win")) return "win";
  if (plat.includes("linux")) return "linux";
  return null;
}

function markMine() {
  const os = detectOS();
  const hero = $("#hero-dl");
  const card = os && $(`.dl[data-os="${os}"]`);
  $$(".dl").forEach((d) => d.classList.toggle("mine", d === card));
  if (card) {
    hero.href = card.href;
    hero.textContent = `Download for ${LABELS[os]}`;
  } else {
    hero.href = "#download";
    hero.textContent = "Download for desktop";
  }
}
markMine();

// The HTML ships with v0.1.2 links, so downloads work without JS or if GitHub is unreachable.
const PATTERNS = { "mac-arm": /mac-arm64\.dmg$/, "mac-intel": /mac-x64\.dmg$/, win: /win-x64\.exe$/, linux: /\.AppImage$/ };
fetch(`https://api.github.com/repos/${REPO}/releases/latest`)
  .then((r) => (r.ok ? r.json() : null))
  .then((rel) => {
    if (!rel || !Array.isArray(rel.assets)) return;
    for (const [os, re] of Object.entries(PATTERNS)) {
      const a = rel.assets.find((x) => re.test(x.name));
      const card = $(`.dl[data-os="${os}"]`);
      if (!a || !card || !String(a.browser_download_url).startsWith(`https://github.com/${REPO}/`)) continue;
      card.href = a.browser_download_url;
      $(".dl-size", card).textContent = `${Math.round(a.size / 1048576)} MB`;
    }
    const v = String(rel.tag_name || "").replace(/^v/, "");
    if (/^[\d.]+$/.test(v)) $("#dl-version").textContent = v;
    markMine();
  })
  .catch(() => {});


/* Hero demo: the app's real answers for this notice (Wakayama, open license). Picking one scrolls the
   page to its sentence, boxes it in red and shows the English, the way the app does. Index = data-t. */
const ANSWERS = [
  { label: "Title", value: "Fiscal Year 2026 Wakayama Prefecture Financial Accounting System Construction Entrustment, Operation and Maintenance, and Equipment and Other Lease", mt: true, page: 1 },
  { label: "Notice date", value: "September 15, 2026", page: 1 },
  { label: "Procurement type", value: "Open competitive bidding", page: 1 },
  { label: "Bid, in person", value: "27 Oct 2026, 14:00 JST", page: 2 },
  { label: "Bid, by mail (must arrive)", value: "26 Oct 2026, 17:00 JST", page: 2 },
  { label: "Eligibility", value: "(2) In carrying out the bidding under (1), each bidder shall present a notification letter confirming that they have been notified by Wakayama Prefecture of their eligibility to participate in this open competitive bidding, or submit a copy thereof.", mt: true, page: 2 },
];

function makeDemo() {
  const stage = $(".stage"), paper = $(".paper"), box = $(".hl-box"), card = $(".field-card"), path = $("#thread-path");
  const picks = $$(".pick");
  const still = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
  let cur = -1, tl, auto = null;

  // Box and thread for answer i, measured after the page has scrolled to it
  function place(i, animate) {
    const a = ANSWERS[i], tgt = $(`.tgt[data-t="${i}"]`, paper), pad = 4;
    const s = stage.getBoundingClientRect(), p = paper.getBoundingClientRect(), r = tgt.getBoundingClientRect(), c = card.getBoundingClientRect();
    gsap.set(box, { left: r.left - p.left + paper.scrollLeft - pad, top: r.top - p.top + paper.scrollTop - pad, width: r.width + pad * 2, height: r.height + pad * 2 });
    const thread = getComputedStyle(path.parentNode).display !== "none"; // hidden on narrow screens
    const x1 = r.left - s.left - pad, y1 = r.top - s.top + Math.min(r.height / 2, 14);
    const x2 = c.left - s.left + c.width * 0.72, y2 = c.top - s.top;
    if (thread) path.setAttribute("d", `M${x1},${y1} C${x1 - 90},${y1 + 10} ${x2 + 60},${y2 - 90} ${x2},${y2}`);
    const len = thread ? path.getTotalLength() : 0;
    $(".f-label", card).textContent = a.label;
    $(".f-value", card).textContent = a.value;
    $(".f-mt", card).textContent = a.mt ? "Machine translation" : "";
    $(".f-page", card).textContent = `p. ${a.page}`;
    if (!animate) return gsap.set([box, path], { opacity: 1, strokeDasharray: "none", scale: 1 });
    gsap.timeline()
      .fromTo(box, { opacity: 0, scale: 1.25 }, { opacity: 1, scale: 1, duration: 0.45, ease: "back.out(2)" })
      .set(path, { strokeDasharray: len, strokeDashoffset: len, opacity: thread ? 1 : 0 })
      .to(path, { strokeDashoffset: 0, duration: 0.6, ease: "power2.inOut" })
      .fromTo(".f-value", { opacity: 0, y: 6 }, { opacity: 1, y: 0, duration: 0.35 }, 0.2)
      .to(card, { scale: 1.03, duration: 0.15, yoyo: true, repeat: 1 }, "-=0.15");
  }

  function show(i) {
    if (i === cur) return;
    cur = i;
    picks.forEach((b) => b.setAttribute("aria-pressed", String(Number(b.dataset.i) === i)));
    const animate = !still();
    const tgt = $(`.tgt[data-t="${i}"]`, paper);
    const top = tgt.getBoundingClientRect().top - paper.getBoundingClientRect().top + paper.scrollTop;
    const y = gsap.utils.clamp(0, paper.scrollHeight - paper.clientHeight, top - paper.clientHeight * 0.2);
    tl?.kill();
    tl = gsap.timeline({ onComplete: () => place(i, animate) })
      .to([box, path], { opacity: 0, duration: animate ? 0.15 : 0 })
      .to(paper, { scrollTop: y, duration: animate ? 0.6 : 0, ease: "power2.inOut" });
  }

  // Someone tapped: stop the tour and follow them
  const choose = (i) => { auto?.(); show(i); };
  picks.forEach((b) => b.addEventListener("click", () => choose(Number(b.dataset.i))));
  paper.addEventListener("click", (e) => { const t = e.target.closest(".tgt"); if (t) choose(Number(t.dataset.t)); });
  // The thread points at a fixed spot, so it goes when the reader scrolls the page by hand
  paper.addEventListener("scroll", () => { if (!tl?.isActive()) gsap.set(path, { opacity: 0 }); }, { passive: true });
  addEventListener("resize", () => { if (cur >= 0) place(cur, false); });

  // Tour through the answers until the reader picks one
  function tour() {
    let n = 0;
    const next = () => { show(n++ % ANSWERS.length); call = gsap.delayedCall(4, next); };
    let call = gsap.delayedCall(2.2, next);
    auto = () => { call.kill(); auto = null; };
    return () => auto?.();
  }
  if (still()) show(0);
  return { tour };
}
const demo = makeDemo();


/* ---------- Motion: only when the reader has not asked for less ---------- */

const mm = gsap.matchMedia();

mm.add("(prefers-reduced-motion: no-preference)", () => {
  heroIntro();
  marquee();
  headings();
  seals();
  bars();
  howThread();
  gsap.from(".dl", { y: 40, opacity: 0, stagger: 0.08, duration: 0.7, ease: "power3.out", scrollTrigger: { trigger: ".dl-grid", start: "top 85%" } });
  return demo.tour();
});

mm.add("(prefers-reduced-motion: no-preference) and (min-width: 961px)", () => {
  showcase();
  roadmap();
  videoGrow(12);
});

mm.add("(prefers-reduced-motion: no-preference) and (max-width: 960px)", () => {
  const undo = showcaseMobile();
  videoGrow(0);
  $$(".road-track li").forEach((li) => gsap.from(li, { opacity: 0, x: -24, duration: 0.7, ease: "power3.out", scrollTrigger: { trigger: li, start: "top 85%" } }));
  return undo;
});

/* Trailer: the player grows to full size as it scrolls in */
function videoGrow(radius) {
  gsap.fromTo(".video video", { scale: 0.8, borderRadius: 28 }, {
    scale: 1, borderRadius: radius, ease: "none",
    scrollTrigger: { trigger: ".video", start: "top 95%", end: "top 40%", scrub: 0.5 },
  });
}

/* Hero: lines rise, the notice slides in, then the citation loop starts */
function heroIntro() {
  const tl = gsap.timeline({ defaults: { ease: "power4.out" } });
  tl.from(".hero-title .line", { yPercent: 60, opacity: 0, filter: "blur(10px)", duration: 1.1, stagger: 0.09 })
    .from(".lede, .hero .cta, #hero-fine", { y: 20, opacity: 0, duration: 0.8, stagger: 0.08 }, "-=0.7")
    .from(".paper", { x: 80, opacity: 0, rotate: 4, duration: 1.2 }, 0.2)
    .from(".paper p:nth-child(-n+10)", { opacity: 0, x: 12, duration: 0.5, stagger: 0.05, ease: "power2.out" }, 0.6)
    .from(".pick", { y: 12, opacity: 0, duration: 0.5, stagger: 0.05 }, 0.9)
    .from(".field-card", { y: 40, opacity: 0, duration: 0.8 }, 1.2);
}


/* Marquee speeds up and reverses with the scroll */
function marquee() {
  const loop = gsap.to(".marquee-track", { xPercent: -50, duration: 40, ease: "none", repeat: -1 });
  ScrollTrigger.create({
    onUpdate(self) {
      const v = self.getVelocity() / 300;
      gsap.to(loop, { timeScale: gsap.utils.clamp(-6, 6, v || 1), duration: 0.2, overwrite: true });
      gsap.to(loop, { timeScale: self.direction, duration: 1.2, delay: 0.2 });
    },
  });
}

/* Section headings: words come out of the ink, one by one */
function headings() {
  $$("main h2").forEach((h) => {
    if (h.closest(".hero") || h.children.length) return;
    const words = h.textContent.split(" ");
    h.setAttribute("aria-label", h.textContent);
    h.innerHTML = words.map((w) => `<span class="w" aria-hidden="true" style="display:inline-block">${w}</span>`).join(" ");
    gsap.from($$(".w", h), {
      opacity: 0, filter: "blur(12px)", y: 18, stagger: 0.06, duration: 0.9, ease: "power3.out",
      scrollTrigger: { trigger: h, start: "top 85%" },
    });
  });
}

function countUp(el) {
  const to = Number(el.dataset.to);
  const o = { v: 0 };
  return gsap.to(o, { v: to, duration: 1.4, ease: "power2.out", onUpdate: () => (el.textContent = Math.round(o.v)) });
}

/* Privacy: the zero lands like a hanko stamp */
function seals() {
  $$(".seal-card").forEach((card) => {
    const tl = gsap.timeline({ scrollTrigger: { trigger: card, start: "top 80%" } });
    tl.from($(".seal", card), { scale: 2.6, rotate: -40, opacity: 0, duration: 0.45, ease: "expo.in" })
      .to(card, { x: 3, duration: 0.05, yoyo: true, repeat: 3 })
      .from($("figcaption", card), { opacity: 0, x: 20, duration: 0.6 }, "-=0.1")
      .add(() => $$("figcaption .count", card).forEach(countUp), "<");
  });
}

function bars() {
  $$(".bar").forEach((b) => {
    const tl = gsap.timeline({ scrollTrigger: { trigger: b, start: "top 85%" } });
    tl.from($(".bar-track i", b), { scaleX: 0, duration: 1.4, ease: "power3.out" }).add(() => countUp($(".count", b)), 0);
  });
}

/* How it works: the thread draws down through the four steps as you scroll */
function howThread() {
  gsap.fromTo(".how-thread", { scaleY: 0, transformOrigin: "top" }, {
    scaleY: 1, ease: "none",
    scrollTrigger: { trigger: ".how-grid", start: "top 70%", end: "bottom 60%", scrub: 0.6 },
  });
  $$(".how-steps li").forEach((li) => {
    gsap.from(li, { opacity: 0.15, x: 30, duration: 0.8, ease: "power3.out", scrollTrigger: { trigger: li, start: "top 70%" } });
    gsap.from($(".n", li), { scale: 0, rotate: -90, duration: 0.6, ease: "back.out(2.5)", scrollTrigger: { trigger: li, start: "top 70%" } });
  });
}

/* Showcase: the window tilts up flat, then steps through the real screenshots */
function showcase() {
  const imgs = $$(".window-shots img");
  const steps = $$(".show-steps li");
  const setStep = (n) => steps.forEach((s, i) => s.classList.toggle("is-on", i === n));
  const tl = gsap.timeline({
    scrollTrigger: {
      trigger: ".show-inner", start: "top top", end: "+=430%", pin: true, scrub: 0.8,
      onUpdate: (self) => setStep(self.progress < 0.31 ? 0 : self.progress < 0.5 ? 1 : self.progress < 0.69 ? 2 : self.progress < 0.88 ? 3 : 4),
    },
  });
  tl.fromTo(".window", { rotateX: 32, rotateY: -14, scale: 0.78, y: 120, transformPerspective: 1400 }, { rotateX: 0, rotateY: 0, scale: 1, y: 0, duration: 1, ease: "power2.out" })
    .to({}, { duration: 0.4 })
    .fromTo(imgs[1], { opacity: 0, scale: 1.06 }, { opacity: 1, scale: 1, duration: 0.5 })
    .to({}, { duration: 0.5 })
    .fromTo(imgs[2], { opacity: 0, scale: 1.06 }, { opacity: 1, scale: 1, duration: 0.5 })
    .to({}, { duration: 0.5 })
    .fromTo(imgs[3], { opacity: 0, scale: 1.06 }, { opacity: 1, scale: 1, duration: 0.5 })
    .to({}, { duration: 0.5 })
    .fromTo(imgs[4], { opacity: 0, scale: 1.06 }, { opacity: 1, scale: 1, duration: 0.5 })
    .to({}, { duration: 0.4 });
}

/* Roadmap: vertical scroll drives a horizontal track */
function roadmap() {
  const track = $(".road-track");
  const dist = () => track.scrollWidth - innerWidth + 80;
  gsap.to(track, {
    x: () => -dist(), ease: "none",
    scrollTrigger: { trigger: ".roadmap", start: "top top", end: () => `+=${dist()}`, pin: true, scrub: 0.6, invalidateOnRefresh: true },
  });
  gsap.from(".road-track li", { opacity: 0, y: 30, stagger: 0.08, duration: 0.6, scrollTrigger: { trigger: ".roadmap", start: "top 70%" } });
}

/* Phones: the same five steps, pinned, with a camera that zooms into the part of each screenshot that matters */
// (Plain functions, not top-level consts: mm.add above calls them while the module is still loading.)
// Transform for the shots box (SHOT * view height wide, origin top left) so rect r fills the view
function camTo([x, y, w, h], view) {
  const SHOT = 1920 / 1000; // screenshot width / height
  const a = view.clientWidth / view.clientHeight;
  const s = 0.95 * Math.min(a / (SHOT * w), 1 / h);
  const fit = (lo, v) => (lo > 0 ? lo / 2 : gsap.utils.clamp(lo, 0, v)); // centered when smaller than the view
  return { x: 100 * fit(a / SHOT - s, a / SHOT / 2 - (x + w / 2) * s), y: 100 * fit(1 - s, 0.5 - (y + h / 2) * s), s };
}
function showcaseMobile() {
  const sec = $(".showcase"), view = $(".window-view"), shots = $(".window-shots");
  const imgs = $$("img", shots), steps = $$(".show-steps li");
  const WHOLE = [0, 0, 1, 1];
  // [x, y, w, h] as fractions of the screenshot, measured by eye
  const CAM = {
    progress: [0.165, 0.1, 0.28, 0.62], // the reading steps
    sent: [0.46, 0.4, 0.38, 0.4], // sentences given to the model
    counts: [0, 0.06, 0.39, 0.5], // Verified / Needs review / Not found and the first answers
    answer: [0.01, 0.3, 0.38, 0.35], // the opened title answer
    pdf: [0.47, 0.42, 0.38, 0.2], // the same sentence boxed in the PDF
    dates: [0.01, 0.07, 0.38, 0.22], // the deadlines
    saved: [0.095, 0.16, 0.69, 0.27], // the saved row in the Library
  };
  sec.classList.add("m-pin");
  const cam = (r, d = 1) => ({
    xPercent: () => camTo(r, view).x, yPercent: () => camTo(r, view).y, scale: () => camTo(r, view).s,
    duration: d, ease: "power2.inOut",
  });
  const fadeIn = (i) => [imgs[i], { opacity: 0 }, { opacity: 1, duration: 0.3 }];
  const marks = []; // timeline times where steps 2 to 5 begin
  const tl = gsap.timeline({
    scrollTrigger: {
      trigger: ".show-inner", start: "top top", end: "+=500%", pin: true, scrub: 0.8, invalidateOnRefresh: true,
      onUpdate: (self) => {
        const t = self.progress * tl.duration();
        const n = marks.filter((m) => t >= m).length;
        steps.forEach((s, i) => s.classList.toggle("is-on", i === n));
      },
    },
  });
  tl.set(shots, cam(WHOLE))
    .to(shots, cam(CAM.progress))
    .to(shots, cam(CAM.sent));
  marks.push(tl.duration());
  tl.to(shots, cam(WHOLE, 0.5))
    .fromTo(...fadeIn(1), "<0.2")
    .to(shots, cam(CAM.counts, 0.8))
    .to({}, { duration: 0.4 });
  marks.push(tl.duration());
  tl.fromTo(...fadeIn(2))
    .to(shots, cam(CAM.answer, 0.8))
    .to(shots, cam(CAM.pdf))
    .to({}, { duration: 0.3 });
  marks.push(tl.duration());
  tl.fromTo(...fadeIn(3))
    .to(shots, cam(CAM.dates))
    .to({}, { duration: 0.4 });
  marks.push(tl.duration());
  tl.to(shots, cam(WHOLE, 0.5))
    .fromTo(...fadeIn(4), "<0.2")
    .to(shots, cam(CAM.saved, 0.8))
    .to({}, { duration: 0.4 });
  return () => sec.classList.toggle("m-pin", false);
}
