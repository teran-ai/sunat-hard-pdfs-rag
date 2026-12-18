// Renders the share image and the icons from the site's own data and the TERÁN brand files (web/brand/):
//   src/app/opengraph-image.png (1200×630) · src/app/apple-icon.png (180×180) · src/app/favicon.ico (16, 32 and 48)
// Fixed files on purpose: a static export would serve a generated /opengraph-image without its extension.
// Run from web/ after changing the title, the colors, the fonts or the star case:  node scripts/brand-images.mjs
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

// Colors and the ledger grid come from the site's own stylesheet, so the image cannot keep an old palette.
const css = read(`${APP}/globals.css`);
const tokens = css.match(/^:root \{[\s\S]*?^\}/m)[0];
const ledger = css.match(/^\.ledger-grid-ink \{[\s\S]*?^\}/m)[0];

const share = `<!doctype html><html lang="es"><head><meta charset="utf-8">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,700..800&family=Onest:wght@400;600&family=Martian+Mono:wdth,wght@75..112.5,400..700&display=block">
<style>
  ${tokens}
  ${ledger}
  * { margin: 0; box-sizing: border-box }
  body { width: 1200px; height: 630px; overflow: hidden; position: relative; color: var(--c-fg); background: radial-gradient(900px 520px at 12% -10%, rgb(63 224 207 / .16), transparent 70%), var(--c-bg); font-family: Onest; font-stretch: 87.5% }
  .ledger-grid-ink { position: absolute; inset: 0 }
  .copy { position: absolute; left: 64px; top: 56px; width: 600px }
  .eyebrow { font: 500 18px "Martian Mono"; font-stretch: 87.5%; letter-spacing: .12em; text-transform: uppercase; color: var(--c-bronze) }
  h1 { margin-top: 22px; font: 800 69px/1.02 "Bricolage Grotesque"; letter-spacing: -.035em }
  h1 em { font-style: normal; color: transparent; background: linear-gradient(100deg, var(--c-accent), var(--c-accent-2)); background-clip: text }
  .lead { margin-top: 24px; font-size: 26px; line-height: 1.4; color: var(--c-muted) }
  .logo { position: absolute; left: 64px; bottom: 50px }
  .logo svg { display: block; height: 42px; width: auto }
  .case { position: absolute; right: 56px; top: 110px; width: 468px; padding: 30px 28px; border: 1px solid var(--c-line-strong); border-radius: 24px; background: linear-gradient(180deg, rgb(255 255 255 / .05), transparent 60%), var(--c-surface); box-shadow: 0 40px 80px -24px #000, 0 0 90px -20px rgb(63 224 207 / .25); transform: rotate(-2deg) }
  .case p { margin-bottom: 12px; font-size: 20px; font-weight: 600 }
  .case p small { float: right; font-size: 17px; font-weight: 400; line-height: 26px; color: var(--c-muted) }
  .case p small.lost-note { color: var(--c-fail) }
  .grid { display: grid; grid-template-columns: repeat(6, 1fr); gap: 6px; font: 600 19px "Martian Mono"; font-stretch: 80%; text-align: center }
  .grid span { padding: 12px 0; border: 1px solid var(--c-line); border-radius: 8px; background: var(--c-sunken) }
  .grid .head { border-color: var(--c-line-strong); background: var(--c-raised); color: var(--c-muted) }
  .grid .lost { border: 1.5px dashed var(--c-fail); background: none; color: var(--c-fail) }
  .grid .ok { border-color: var(--c-ok); background: var(--c-ok-soft); color: var(--c-ok) }
  .grid .bad { border-color: var(--c-fail); background: var(--c-fail-soft); color: var(--c-fail) }
  .beam { height: 3px; margin: 28px -44px 24px; border-radius: 2px; background: var(--c-scan); box-shadow: 0 0 26px 7px rgb(242 181 68 / .4) }
</style></head><body>
<div class="ledger-grid-ink"></div>
<div class="case">
  <p>PDF oficial <small>último dígito del RUC</small></p>
  <div class="grid">${digits.map((h) => `<span class="head">${h}</span>`).join("")}${official.join("")}</div>
  <div class="beam"></div>
  <p>Lo que leyó el OCR <small class="lost-note">sin cabecera</small></p>
  <div class="grid">${digits.map(() => `<span class="lost">?</span>`).join("")}${ocr.join("")}</div>
</div>
<div class="copy">
  <div class="eyebrow">RAG local · evaluado a mano</div>
  <h1>Cuando el PDF<br>es difícil, <em>¿dónde<br>se pierde<br>la respuesta?</em></h1>
  <p class="lead">Documentos de la SUNAT: escaneados,<br>columnas y tablas.</p>
</div>
<div class="logo">${logo}</div>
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
