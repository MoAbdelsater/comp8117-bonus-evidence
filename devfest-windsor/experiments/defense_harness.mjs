// Whiteboard defense harness: runs the live moabdelsater.com signature in headless
// Edge, applies one change in the page (the DOM or CSS equivalent of the source
// change), pauses the hero's CSS animations and seeks them to fixed times, and
// saves a screenshot of the signature at each time plus the animation timings.
// Usage: node defense_harness.mjs <outdir>
// Judge: the running site. No variant edits the repository.
import { spawn } from "node:child_process";
import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { tmpdir } from "node:os";

const URL = "https://moabdelsater.com/";
const OUT = process.argv[2] ?? "results";
const EDGE = "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe";
const PORT = 9352;
const W = 1280, H = 800;

const browser = spawn(EDGE, [
  "--headless=new", "--disable-gpu", "--hide-scrollbars",
  `--remote-debugging-port=${PORT}`, `--user-data-dir=${join(tmpdir(), "defense-" + Date.now())}`,
  `--window-size=${W},${H}`, "about:blank",
]);
process.on("exit", () => browser.kill());
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

let target;
for (let i = 0; i < 50 && !target; i++) {
  await sleep(200);
  try { target = (await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json()).find((t) => t.type === "page"); } catch {}
}
const ws = new WebSocket(target.webSocketDebuggerUrl);
await new Promise((r) => ws.addEventListener("open", r, { once: true }));
let id = 0;
const pending = new Map();
const events = [];
ws.addEventListener("message", (ev) => {
  const m = JSON.parse(ev.data);
  if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); }
  else if (m.method) events.push(m.method);
});
const send = (method, params = {}) => new Promise((res) => { const n = ++id; pending.set(n, res); ws.send(JSON.stringify({ id: n, method, params })); });
const js = async (expr) => {
  const r = await send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true });
  if (r.result?.exceptionDetails) throw new Error(JSON.stringify(r.result.exceptionDetails));
  return r.result?.result?.value;
};
const frames = () => js("new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r(true))))");

await send("Page.enable");
await send("Runtime.enable");
await send("Emulation.setDeviceMetricsOverride", { width: W, height: H, deviceScaleFactor: 1, mobile: false });

async function load(reduced) {
  await send("Emulation.setEmulatedMedia", { features: [{ name: "prefers-reduced-motion", value: reduced ? "reduce" : "no-preference" }] });
  events.length = 0;
  await send("Page.navigate", { url: URL });
  for (let i = 0; i < 100 && !events.includes("Page.loadEventFired"); i++) await sleep(100);
  await js("document.fonts.ready.then(() => true)");
}

// Hero pens' animations, and their timing (ms). startTime is on the document
// timeline, whose origin is the navigation start: "from page load" = start + end.
const HERO_ANIMS = "document.getAnimations().filter(a => a.effect && a.effect.target && a.effect.target.closest('.hero-signature'))";
const heroTiming = () => js(`(() => {
  const as = ${HERO_ANIMS};
  const ends = as.map(a => a.effect.getComputedTiming().endTime);
  const starts = as.map(a => a.startTime);
  const pens = document.querySelectorAll('.hero-signature .signature-pens path').length;
  return { animations: as.length, pens, startMin: Math.min(...starts), startMax: Math.max(...starts),
           lastEnd: Math.max(...ends), firstDelay: Math.min(...as.map(a => a.effect.getTiming().delay)),
           loadEventEnd: performance.getEntriesByType('navigation')[0]?.loadEventEnd ?? null,
           strokeStarts: as.map(a => a.effect.getTiming().delay) };
})()`);

async function heroClip() {
  const r = await js("(() => { const b = document.querySelector('.hero-signature svg').getBoundingClientRect(); return [b.x, b.y, b.width, b.height]; })()");
  const pad = 10;
  return { x: r[0] - pad, y: r[1] - pad, width: r[2] + 2 * pad, height: r[3] + 2 * pad, scale: 2 };
}
async function shot(clip, file) {
  const s = await send("Page.captureScreenshot", { format: "png", clip });
  writeFileSync(file, Buffer.from(s.result.data, "base64"));
}

// Seek every hero animation to t ms (paused) and capture.
async function seekSeries(name, times, clip) {
  const dir = join(OUT, "frames", name);
  mkdirSync(dir, { recursive: true });
  for (const t of times) {
    await js(`${HERO_ANIMS}.forEach(a => { a.pause(); a.currentTime = ${t}; }), true`);
    await frames();
    await shot(clip, join(dir, `t${String(Math.round(t)).padStart(5, "0")}.png`));
  }
}

const VARIANTS = {
  baseline: "true",
  // C1: Signature.tsx without pathLength={1}: React would not emit the attribute.
  C1_no_pathLength: "document.querySelectorAll('.signature-pens path').forEach(p => p.removeAttribute('pathLength')), true",
  // C2: Signature.css with stroke-dasharray: 1 1 (same selector, later in the cascade).
  C2_dasharray_1_1: "(() => { const s = document.createElement('style'); s.textContent = '.signature-pens path{stroke-dasharray:1 1}'; document.head.appendChild(s); return true; })()",
};
// Exploratory, not predicted (run with --explore): is "1 2" load-bearing once
// visibility: hidden is gone? X1 = C3 alone, X2 = C2 and C3 together.
const VIS = "(() => { const s = document.createElement('style'); s.textContent = '.signature--write .signature-pens path{visibility:visible}'; document.head.appendChild(s); return true; })()";
const EXPLORE = {
  baseline: "true",
  X1_no_visibility_hidden: VIS,
  X2_dasharray_1_1_and_no_visibility: `${VIS}, ${VARIANTS.C2_dasharray_1_1}`,
};
const EXPLORING = process.argv.includes("--explore");

const report = { url: URL, viewport: [W, H], when: new Date().toISOString(), runs: {} };
mkdirSync(OUT, { recursive: true });

if (!EXPLORING) {
// B1: five fresh loads, motion allowed, real clock (no seeking).
report.runs.B1 = [];
for (let i = 0; i < 5; i++) {
  await load(false);
  report.runs.B1.push(await heroTiming());
}

}
// Dense time grid for the hero (ms on each animation's own clock).
const grid = [];
for (let t = 0; t <= 2400; t += 50) grid.push(t);

for (const [name, expr] of Object.entries(EXPLORING ? EXPLORE : VARIANTS)) {
  await load(false);
  await js(`${HERO_ANIMS}.forEach(a => a.pause()), true`);
  await js(expr);
  const timing = await heroTiming();
  const clip = await heroClip();
  // Sanity check that the change took effect: the last hero pen, seeked to 0 ms.
  await js(`${HERO_ANIMS}.forEach(a => { a.pause(); a.currentTime = 0; }), true`);
  const computed = await js(`(() => { const ps = document.querySelectorAll('.hero-signature .signature-pens path'); const p = ps[ps.length - 1]; const c = getComputedStyle(p);
    return { pathLength: p.getAttribute('pathLength'), dasharray: c.strokeDasharray, dashoffset: c.strokeDashoffset, visibility: c.visibility }; })()`);
  await seekSeries(name, grid, clip);
  // Each stroke's first instant (its delay + 1 ms), for the first 40 strokes.
  const starts = [...new Set(timing.strokeStarts.map((d) => Math.round(d)))].sort((a, b) => a - b).slice(0, 40);
  await seekSeries(`${name}_strokestarts`, starts.map((d) => d + 1), clip);
  report.runs[name] = { computed, clip, strokeStartsSampled: starts, lastEnd: timing.lastEnd };
}

if (!EXPLORING) {
// B2: reduced motion. Hero right after load; navbar on scroll down then up.
async function navbar(name, reduced) {
  await load(reduced);
  const out = { heroAnimations: (await heroTiming()).animations };
  const hc = await heroClip();
  const dir = join(OUT, "frames", name);
  mkdirSync(dir, { recursive: true });
  await shot(hc, join(dir, "hero-after-load.png"));
  const nclip = await js("(() => { const b = document.querySelector('.logo-wordmark').getBoundingClientRect(); return {x: b.x - 6, y: b.y - 6, width: 360, height: b.height + 12, scale: 2}; })()");
  await js("window.scrollTo({top: 900, behavior: 'instant'}), true");
  await sleep(2500);
  out.scrolledClass = await js("document.querySelector('.logo-wordmark').className");
  await shot(nclip, join(dir, "nav-collapsed.png"));
  await js("window.scrollTo({top: 0, behavior: 'instant'}), true");
  const t0 = Date.now();
  out.navFrames = [];
  for (const ms of [30, 150, 400, 800, 1500, 2600]) {
    while (Date.now() - t0 < ms) await sleep(5);
    const f = join(dir, `nav-up-${String(ms).padStart(4, "0")}ms.png`);
    await shot(nclip, f);
    out.navFrames.push(ms);
  }
  out.expandedClass = await js("document.querySelector('.logo-wordmark').className");
  report.runs[name] = out;
}
await navbar("B2_reduced_motion", true);
await navbar("B2_motion_allowed", false);
}

writeFileSync(join(OUT, EXPLORING ? "timings-explore.json" : "timings.json"), JSON.stringify(report, null, 2));
if (!EXPLORING) console.log(JSON.stringify({ B1: report.runs.B1.map((r) => ({ ...r, strokeStarts: undefined })), B2: [report.runs.B2_reduced_motion, report.runs.B2_motion_allowed] }, null, 2));
ws.close();
browser.kill();
process.exit(0);
