// Renders the share image and the icons from the site's own data and the TERÁN brand files (web/brand/):
//   src/app/opengraph-image.png (1200×630) · src/app/apple-icon.png (180×180) · src/app/favicon.ico (16, 32 and 48)
// Fixed files on purpose: a static export would serve a generated /opengraph-image without its extension.
// Run from web/ after changing the title, the fonts or the star case:  node scripts/brand-images.mjs
// Needs Google Chrome (CHROME=path to override) and a network connection for the web fonts.

import { execFileSync } from "node:child_process";
import { mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { pathToFileURL } from "node:url";

const CHROME = process.env.CHROME ?? "C:/Program Files/Google/Chrome/Application/chrome.exe";
const APP = "src/app";
const read = (path) => readFileSync(path, "utf8");
const json = (name) => JSON.parse(read(`data/${name}.json`));
const tmp = mkdtempSync(join(tmpdir(), "brand-"));

function shoot(html, width, height, out) {
  const page = join(tmp, "page.html");
  writeFileSync(page, html);
  execFileSync(
    CHROME,
    [
      "--headless=new",
      "--hide-scrollbars",
      "--force-device-scale-factor=1",
      "--default-background-color=00000000",
      "--virtual-time-budget=8000",
      `--user-data-dir=${join(tmp, "profile")}`,
      `--window-size=${width},${height}`,
      `--screenshot=${out}`,
      pathToFileURL(page).href,
    ],
    { stdio: "ignore" },
  );
  return readFileSync(out);
}

// ── Share image ──────────────────────────────────────────────────────────────

// The star case whose answer gave a wrong date, as on the home page: the OCR keeps the dates and loses their header.
const star = json("hard-pdfs").star_case;
const questions = json("questions");
const answerOf = (key) => questions.find((q) => q.key === key).answer;
const ocrDates = (r) => r.ocr_text.split(/\s+(?=\d+\S? día)/);
const row = star.rows.find((r) => ocrDates(r).some((d) => answerOf(r.key).includes(d)));
const columns = Object.entries(row.original).filter(([digit]) => /^\d/.test(digit));
const digits = columns.map(([digit]) => digit.replace(" y ", "·"));
const official = columns.map(
  ([digit, date]) => `<span class="${digit === row.column ? "ok" : ""}">${date.split(" ")[0]}</span>`,
);
const ocr = ocrDates(row)
  .slice(0, columns.length)
  .map((d) => `<span class="${answerOf(row.key).includes(d) ? "bad" : ""}">${d.split(" ")[0]}</span>`);
const logo = read("brand/teran-fondo-oscuro.svg").replace(/<rect[^>]*\/>/, "");

const share = `<!doctype html><html lang="es"><head><meta charset="utf-8">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Syne:wght@700&family=Sora:wght@400&family=IBM+Plex+Mono:wght@500&display=block">
<style>
  * { margin: 0; box-sizing: border-box }
  body { width: 1200px; height: 630px; overflow: hidden; position: relative; color: #f3f0e8; background: #0c1927; font-family: Sora }
  .glow { position: absolute; right: -60px; top: 40px; width: 620px; height: 560px; background: radial-gradient(closest-side, rgb(255 107 94 / .15), transparent) }
  .lattice { position: absolute; inset: 0; opacity: .1; background: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='48' height='48' fill='none' stroke='%2398a2b6'%3E%3Cpath d='M0 24h8v-8h8V8h8V0M48 24h-8v8h-8v8h-8v8'/%3E%3Cpath d='M24 0v8h8v8h8v8h8M24 48v-8h-8v-8H8v-8H0' opacity='.45'/%3E%3C/svg%3E"); mask: linear-gradient(to right, transparent 38%, #000 80%) }
  .copy { position: absolute; left: 72px; top: 62px; width: 600px }
  .eyebrow { display: flex; align-items: center; gap: 16px; font: 500 19px "IBM Plex Mono"; letter-spacing: .14em; text-transform: uppercase; color: #c9ad7d }
  .eyebrow::before { content: ""; width: 36px; height: 2px; background: #ff6b5e }
  h1 { margin-top: 24px; font: 700 58px/1.06 Syne; letter-spacing: -.03em }
  h1 em { font-style: normal; color: #ff6b5e }
  .lead { margin-top: 24px; font-size: 24px; line-height: 1.45; color: #a3adbd }
  .logo { position: absolute; left: 72px; bottom: 54px }
  .logo svg { display: block; height: 46px; width: auto }
  .rule { position: absolute; inset: auto 0 0; height: 6px; background: linear-gradient(to right, #ff6b5e, #b3261e 45%, transparent) }
  .case { position: absolute; right: 64px; top: 150px; width: 432px; padding: 26px; border: 1px solid #34486a; border-radius: 22px; background: #111f31 }
  .case p { margin-bottom: 10px; font-size: 16px; color: #a3adbd }
  .grid { display: grid; grid-template-columns: repeat(6, 1fr); gap: 5px; font: 500 18px "IBM Plex Mono"; text-align: center }
  .grid + p { margin-top: 24px }
  .grid span { padding: 9px 0; border: 1px solid #22324a; border-radius: 6px }
  .grid .head { border-color: #34486a; background: #0e1a2a }
  .grid .lost { border: 1px dashed #ff8f85; color: #ff8f85 }
  .grid .ok { border-color: #74d39c; background: #12301f; color: #74d39c }
  .grid .bad { border-color: #ff8f85; background: #3b1a1b; color: #ff8f85 }
</style></head><body>
<div class="lattice"></div><div class="glow"></div>
<div class="case">
  <p>PDF oficial</p>
  <div class="grid">${digits.map((h) => `<span class="head">${h}</span>`).join("")}${official.join("")}</div>
  <p>Lo que leyó el OCR</p>
  <div class="grid">${digits.map(() => `<span class="lost">?</span>`).join("")}${ocr.join("")}</div>
</div>
<div class="copy">
  <div class="eyebrow">RAG · evaluado a mano · 100 % local</div>
  <h1>Cuando el PDF es difícil, ¿dónde <em>se pierde la respuesta?</em></h1>
  <p class="lead">Documentos de la SUNAT: escaneados,<br>columnas y tablas.</p>
</div>
<div class="logo">${logo}</div>
<div class="rule"></div>
<script>
  // the brand file has generous margins: crop to the drawing so the logo aligns with the text
  const svg = document.querySelector(".logo svg"), box = svg.getBBox();
  svg.setAttribute("viewBox", [box.x, box.y, box.width, box.height].join(" "));
  svg.removeAttribute("width"); svg.removeAttribute("height");
</script>
</body></html>`;
shoot(share, 1200, 630, join(process.cwd(), APP, "opengraph-image.png"));

// ── Icons ────────────────────────────────────────────────────────────────────

const icon = read("brand/teran-icono-oscuro.svg");
const iconPage = (svg, size) =>
  `<!doctype html><style>*{margin:0}svg{display:block;width:${size}px;height:${size}px}</style>${svg}`;

// iOS rounds the corners itself: square background, no transparent corners
shoot(iconPage(icon.replace(/ rx="\d+"/, ""), 180), 180, 180, join(process.cwd(), APP, "apple-icon.png"));

// .ico with PNG entries: header, one 16-byte directory entry per size, then the images
const sizes = [16, 32, 48];
const images = sizes.map((s) => shoot(iconPage(icon, s), s, s, join(tmp, `${s}.png`)));
const header = Buffer.alloc(6 + 16 * sizes.length);
header.writeUInt16LE(1, 2);
header.writeUInt16LE(sizes.length, 4);
let offset = header.length;
sizes.forEach((s, i) => {
  const at = 6 + 16 * i;
  header.writeUInt8(s, at);
  header.writeUInt8(s, at + 1);
  header.writeUInt16LE(1, at + 4);
  header.writeUInt16LE(32, at + 6);
  header.writeUInt32LE(images[i].length, at + 8);
  header.writeUInt32LE(offset, at + 12);
  offset += images[i].length;
});
writeFileSync(join(APP, "favicon.ico"), Buffer.concat([header, ...images]));
console.log(`star case ${row.key}: expected "${row.expected}"`);
