# Public site

[Versión en español](README.es.md) · [Project README](../README.md)

Static site of the RAG on hard SUNAT PDFs: the evaluation questions with their answers, citations, retrieved passages and
verdict, and the layer where each failure was lost.

The answers were generated beforehand, with the RAG running locally. No model is queried here, and there is no backend,
database or environment variable. The site is in Spanish.

## Pages

| Route | Content |
|---|---|
| `/` | What it is, the figures of the three sets apart, and the layer where each answer is lost |
| `/pdf-dificiles/` | The scanned schedule (Q11 of both sets) and each reading problem, before and after |
| `/preguntas/` | The 40 questions, with search and filters by set, verdict, type and failure layer |
| `/preguntas/[key]/` | One question (`dev-11`, `demo-11`): answer, citations, passages, verdict and note |
| `/evaluacion/` | The three sets, each with its caveat, by type and by layer |
| `/experimentos/` | The changes tried, adopted and discarded, with their cause |
| `/pipeline/` | From the PDF to the answer, with models, parameters and documents |

## Quick start

Node.js 24 and pnpm 11. Python, Ollama and a GPU are not needed. The build downloads the fonts from Google Fonts, so it needs
a connection.

```bash
cd web
pnpm install
pnpm dev          # http://localhost:3000
```

| Command | What it does |
|---|---|
| `pnpm build` | Validates `data/` and writes the site to `out/` |
| `pnpm preview` | Serves `out/` locally (`pnpm build` first) |
| `pnpm typecheck` · `pnpm lint` · `pnpm test` | Types, ESLint and Vitest |

## Data

`data/*.json` is written by `scripts/export_web.py` from the graded workbooks, without the LLM. **Never edit it by hand.**
From the repo root:

```bash
.venv/Scripts/python -m scripts.export_web          # writes web/data/
.venv/Scripts/python -m scripts.export_web --check  # only checks
```

- **Contract:** `src/shared/data/schema.ts` mirrors what the exporter writes; change both together. If a file does not match
  it, or the data does not add up, the build fails.
- **Blind set:** only its figures and the sentence on B3 of the README. The three sets are never added up.
- **Guides:** excerpts of at most 300 characters with the link to the official PDF. The norms go whole.
- **Scans:** they are synthetic, made from the official PDF. The site says so where they appear.

## Visual identity

Same logo and menu as the first project; its own colors, type and motif, drawn from what this RAG is about:

- **Gaceta palette:** ink and paper (near-black with a turquoise cast in dark, paper and white cards in light) and the
  TERÁN turquoise as the only accent. Red means a failed answer and nothing else; layer tags are neutral. Every
  text/background pair passes WCAG AA (ratios in `globals.css`). Status colors are saturated; in dark, cards carry a
  lit top edge and a deep shadow, and a turquoise glow sits behind the top of every page.
- **Type:** Bricolage Grotesque for titles and big figures, Onest for reading, Martian Mono (narrowed to 87.5 %) for
  what the OCR read, data and citations. All through `next/font`, served by the site itself.

- **Ledger grid** behind the hero (`.ledger-grid-ink`), in place of the Andean lattice of the first project.
- **The scanner** (home, `ScannerStage`): the synthetic scan of #5 lies on a desk in perspective and a beam crosses it;
  the boxes the OCR found light up, the digit header is lost, and two cards follow the case to its wrong answer. The
  loop pauses out of view (`PlayOnView watch`). Flat on a phone.
- **X-ray** (`/pdf-dificiles/`, `ScanXRay`): drag the handle, or use the arrow keys on it, to see the scan as the OCR
  read it: its 84 dates from `chunks.json`, errors included, and the header empty.
- **The scan** is the only image derived from `data/`, labelled as a test scan wherever it shows;
  `.venv/Scripts/python -m scripts.export_web_scan` writes it again. Its grid is in `src/shared/scan/geometry.ts`,
  measured on its pixels.
- **Scanner colors:** `scan` (amber, the beam and the handle) and `ocr` (what the OCR found, the accent turquoise).
- **Verdicts:** a solid disc with its icon plus the word; score bars split into segments, with the numbers next to them.
- **One pictogram per hard-PDF problem** (`ProblemIllustration`), our own drawings: no figure, no text of the documents.
- **Icons** (`lucide-react`, `src/shared/ui/icons.tsx`): one per page header, section, set, layer, pipeline step and grading
  criterion, always in the same glowing turquoise ring as the pipeline nodes and always next to the words that say the same (hidden from screen
  readers). A layer has the same icon everywhere.
- **Fine motion:** bars grow as they scroll into view and glow in dark, verdict discs land like a stamp, cards that lead
  somewhere light up on hover, the main button has a sweep and the accent words of titles slide in a gradient once.
- Motion is CSS only (scroll timelines where the browser has them). With reduced motion every animation shows its last
  frame.

## Share image and icons

`node scripts/brand-images.mjs` draws them again from the data, with the colors of `globals.css`. It needs Google Chrome and a connection.

## Architecture

`src/app/` holds the routes, `src/features/` one folder per page, and `src/shared/` the data, the design and the pure helpers.
Dependencies: `app → features → shared`. The full rules are in [`CLAUDE.md`](CLAUDE.md).

## Deployment

Vercel, from the command line and with no environment variables. From `web/`, with `main` up to date:

```bash
pnpm dlx vercel --prod
```

The repo is not connected to Vercel: the Hobby plan does not deploy private repos of an organization. A merge to `main`
does not update the site until the command is run again.

The public address and `repoPublic`, which shows the
GitHub link in the footer, are in `src/shared/config/site.ts`. `repoPublic` is `false` today: the repo is private.

The texts in `data/` belong to their issuers. This is not an official SUNAT site.
