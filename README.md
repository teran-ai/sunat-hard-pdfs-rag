<a href="https://rag-sunat-pdf.vercel.app">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/img/banner-en-dark.svg">
    <img src="docs/img/banner-en-light.svg" alt="When the PDF is hard, where does the answer get lost? A row of the official schedule with the last digits of the RUC and, below, the same row as the OCR read it, without them." width="100%">
  </picture>
</a>

# sunat-hard-pdfs-rag

[Versión en español](README.es.md)

**A local RAG over Peruvian tax PDFs that are hard to read: scans, multi-column pages and tables.** It answers in Spanish
questions about the Régimen MYPE Tributario (RMT, the tax regime for small companies), cites the document and page of each
claim, and says what its sources do not cover. Every answer was graded by hand, and every failure was traced to the layer
that lost it. 100% local with Ollama: no external APIs.

**[Live site](https://rag-sunat-pdf.vercel.app)** · [Results](#results) · [The hard part](#the-hard-part-reading-the-pdf) ·
[How it works](#how-it-works) · [Experiments](#experiments) · [Installation](#installation) · [Usage](#usage) ·
[Limits](#known-limitations) · [Documentation](#documentation)

## Results

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/results-en-dark.svg">
  <img src="docs/img/results-en-light.svg" alt="Correct answers by set: blind 9 of 15, demo 17 of 22, development 12 of 18. The table below has every figure." width="100%">
</picture>

Hand-graded with the same criterion on the three sets. A missing or wrong citation does not change the verdict; it is
counted apart.

| Set | Questions | ✅ Correct | ⚠️ Partial | ❌ Wrong |
|---|---:|---:|---:|---:|
| **Blind**, run once with the system frozen (2026-12-17) | 15 | 9 | 4 | 2 |
| **Demo**, run once with the system frozen (2026-12-18); not blind | 22 | 17 | 1 | 4 |
| **Development**, used to tune the system | 18 | 12 | 3 | 3 |

**The sets are never added up**, because each one measures something else. The demo set was written by someone who already
knew the corpus and the failures of the system. The blind set was read to verify it and to design the calculation step, so
it is not fully blind, and its questions are not published.

<details>
<summary><b>Blind set by type</b></summary>

| Type | n | ✅ | ⚠️ | ❌ | Citation error |
|---|---:|---:|---:|---:|---:|
| calc | 1 | 0 | 1 | 0 | 0 |
| false_premise | 1 | 1 | 0 | 0 | 0 |
| guide | 4 | 2 | 2 | 0 | 1 |
| norm | 4 | 3 | 0 | 1 | 0 |
| out_of_scope | 2 | 2 | 0 | 0 | 0 |
| partial | 2 | 0 | 1 | 1 | 0 |
| table | 1 | 1 | 0 | 0 | 0 |
| **total** | **15** | **9** | **4** | **2** | **1** |

- **Most serious failure (B3, `norm`):** the answer presents a repealed article as in force, although the passage it
  received states the repeal.
- n is small: types with 1 or 2 rows support no conclusion. It is a single run of a system that is sensitive to small
  prompt changes. Details: [`docs/plan-blind-run.md`](docs/plan-blind-run.md) (Spanish).

</details>

### Where the answers are lost

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/layers-en-dark.svg">
  <img src="docs/img/layers-en-light.svg" alt="Partial and wrong answers by layer. Development set: extraction 1, chunking 0, retrieval 3, generation 2. Demo set: extraction 1, chunking 0, retrieval 1, generation 3." width="100%">
</picture>

A wrong answer does not say what to fix. Each one was traced by hand to the layer that lost it: the PDF was misread, the
fact was split between chunks, the chunk never reached the model, or the model had it and still answered badly.

## The hard part: reading the PDF

If reading the PDF loses a fact, no model gets it back. These problems were found in the corpus and fixed one at a time:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/reading-en-dark.svg">
  <img src="docs/img/reading-en-light.svg" alt="Before and after. OCR, numbers kept: 74.0% to 97.6%. Columns, text in the right order: 46.5% to 90.3%." width="100%">
</picture>

| Problem | What happened | Fix | Before → after |
|---|---|---|---|
| **OCR changes article numbers** | `°` is read as `9`: article 85° becomes 859 | Restore the `°`, only in text that came from OCR | Numbers kept: 74.0% → 97.6% |
| **Multi-column pages** | Reading side to side interleaves two norms | Crop and read each column whole, set per document | Continuity: 46.5% → 90.3% |
| **Tables without context** | Two schedules are identical except for the dates | Each table is a chunk and carries the paragraph that introduces it | Dev Q5: ❌ → ✅ |
| **Footnote marks in cells** | The note number sticks to the word or the figure | Split off small raised digits inside tables too | Glued marks: 7 → 0 |
| **Two-column definitions** | The second line of a term is read inside its neighbour's definition | That line goes back to its term | Mixed chunks: 2 → 0 |

**A low character error rate hides corrupt numbers.** The scanned decree had only 0.4% of wrong characters, but it had lost a
quarter of its numbers. In legal text, the figure to watch is how many numbers survive. On a scan that was not used to write
the `°` rule, it went from 93.5% to 97.1%, with one false correction.

**Still unsolved:** in the scanned monthly schedule, the OCR reads the seven dates of each row but loses the header that says
which RUC digit each date belongs to. No OCR option tried recovered it without hurting the other scan. The site shows it as
an open case.

The two scans are **synthetic**: the official PDFs were rasterized with noise and a slight rotation. That keeps the exact
text as a reference, so the OCR can be measured.

[![Problems fixed when reading the PDFs, with a drawing and the figures before and after (site in Spanish)](docs/img/web-fixes.webp)](https://rag-sunat-pdf.vercel.app/pdf-dificiles/)

## How it works

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/pipeline-en-dark.svg">
  <img src="docs/img/pipeline-en-light.svg" alt="Once per document: extract, clean, chunk, index. On every question: search, rerank, calculate, answer." width="100%">
</picture>

- **Corpus:** 7 official documents, 297 chunks of at most 600 tokens. List, links and why each one is there:
  [`docs/corpus.md`](docs/corpus.md) (Spanish).
- **Extraction:** pdfplumber, and Tesseract only for scans and pages without text. Personal data in the guides' worked
  examples is masked before indexing.
- **Retrieval:** exact cosine over bge-m3 embeddings gives 50 candidates; the reranker keeps 10, at most 4 per document,
  plus up to 2 that the cap left out.
- **Calculation by code:** if the question gives a net income, the code computes the annual tax and the model only explains
  it. If it asks for the rates without an amount, their sources are added to the context.
- **Answer:** `gemma4:26b` with temperature 0 and a fixed seed, using only those chunks. Afterwards, code rewrites any altered
  citation into the exact one and adds the disclaimer.

Models and revisions are pinned in [`src/config.py`](src/config.py), and each run records the version of Ollama: an
automatic update changed 8 of 18 answers with the same model and the same context.

## Experiments

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/progress-en-dark.svg">
  <img src="docs/img/progress-en-light.svg" alt="Development set, from 8 correct, 4 partial and 6 wrong at the baseline to 12, 3 and 3 after the last adopted change." width="100%">
</picture>

21 changes were measured one at a time: **9 adopted, 12 discarded**. The chart shows the adopted ones that moved the score.
One of them lowered it and stayed, because it fixed a wrong law number.

| | Change | Why |
|---|---|---|
| ✅ | Top 10 instead of top 8 | Sources left at positions 9 and 10 reach the model |
| ✅ | Context of the tables | Without its paragraph, nobody knows whom a schedule applies to |
| ✅ | Exact search instead of HNSW | Same quality; the approximate index returned other candidates in each process |
| ✅ | Tax computed in code | The model had both rates and left one out |
| ❌ | Query rewriting (3 variants) | It finds more sources, but breaks answers that were correct |
| ❌ | Chunk enrichment with an LLM | Almost the whole corpus is about paying taxes: competing chunks rise too |
| ❌ | Extra prompt rules (3 variants) | They changed 10 to 12 of 18 answers without a gain worth keeping |
| ❌ | Sharper images, binarization, other OCR modes | They hurt at least one of the two scans |

All of them, with their figures: [site](https://rag-sunat-pdf.vercel.app/experimentos/) ·
[`eval/experiments.csv`](eval/experiments.csv) · [`docs/bitacora.md`](docs/bitacora.md) (Spanish).

## Installation

Python 3.14, [Tesseract](https://github.com/tesseract-ocr/tesseract) with Spanish (`spa`) and [Ollama](https://ollama.com)
with `gemma4:26b`. The commands use Git Bash on Windows; on Linux or macOS, replace `.venv/Scripts/python` with
`.venv/bin/python`.

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
ollama pull gemma4:26b
```

<details>
<summary><b>torch: GPU or CPU</b></summary>

`requirements.txt` pulls torch from PyPI, which on Windows is the CPU-only build. It works, only slower. For an NVIDIA GPU,
install the CUDA build; pinning `torch==2.15.0` alone is not enough, because pip treats the installed `+cpu` build as
satisfying it:

```bash
.venv/Scripts/python -m pip install "torch==2.15.0+cu134" --index-url https://download.pytorch.org/whl/cu134
.venv/Scripts/python -c "import torch; print(torch.__version__, torch.cuda.is_available())"   # 2.15.0+cu134 True
```

</details>

## Usage

**1. Build the index.** The PDFs are not versioned: the first script downloads them from the official sites and checks their
sha256.

```bash
export TESSERACT_CMD="C:/Program Files/Tesseract-OCR/tesseract.exe"
.venv/Scripts/python -m scripts.download             # official PDFs -> data/raw/
.venv/Scripts/python -m scripts.make_scans           # synthetic scans -> data/scanned/ (fixed seed)
.venv/Scripts/python -m scripts.download_tokenizer   # bge-m3 tokenizer, once
.venv/Scripts/python -m scripts.chunk                # -> data/processed/chunks.jsonl
.venv/Scripts/python -m scripts.report_chunks        # summary and checks (exit 1 if one fails)
.venv/Scripts/python -m src.index                    # embeddings -> Chroma, data/index/
```

**2. Run the evaluation.** It writes a workbook to `eval/results/` with the answers, the automatic checks and an empty column
for the manual grade.

```bash
.venv/Scripts/python -m eval.run --label my-run                             # the 18 development questions
.venv/Scripts/python -m eval.run --label my-run --ids 1,4                   # only some of them
.venv/Scripts/python -m eval.run --label my-run --compare <graded.xlsx>     # grade only what changed
```

**3. Tests.** `.venv/Scripts/python -m pytest -q tests`

Once the models are in the local cache, `HF_HUB_OFFLINE=1` keeps them from being looked up online.

## The site

[![Evaluation page: results of the blind set with its caveat, its score bar and the detail by type (site in Spanish)](docs/img/web-evaluation.webp)](https://rag-sunat-pdf.vercel.app/evaluacion/)

[rag-sunat-pdf.vercel.app](https://rag-sunat-pdf.vercel.app) is a static Next.js site, in Spanish, with the 40 questions of the
demo and development sets: their answers, citations, retrieved chunks, grades and, when they fail, the layer. **The answers
are pregenerated by this system running locally**, so visitors cannot ask their own. Pages, data and deployment:
[`web/README.md`](web/README.md).

## Project structure

```
src/        extraction, chunking, index, search, calculation and answer
scripts/    downloads, reports, diagnosis, exports to the site, images of this README
prompts/    prompts, in Spanish
eval/       question sets, graded runs, experiments
tests/      pytest suite
docs/       corpus, log, playbook, design of each experiment
web/        static site (Next.js)
data/       PDFs, scans, chunks and index; never versioned
```

## Known limitations

- **False premises (generation):** the model does not correct the premise although the source is in its context. In Q7
  (development) and Q19 (demo) it answers that the documents do not cover the question; in Q20 (demo) it answers as if the
  premise were true. Of the 4 questions of this type in the three sets, only the blind set's was correct.
- **Repealed article (generation):** in B3 (blind set) it presents a repealed article as in force, although the passage it
  received states the repeal.
- **Scanned schedule (extraction):** the header with the RUC digits is lost, so its dates cannot be assigned.
- **A list without its introduction (chunking):** `cartilla-2025-0016` ends at the sentence that introduces a list, and the
  next chunk starts the list without it.
- **Small corpus, small sets:** one topic, 7 documents and three sets of 15 to 22 questions.
- **Not tax advice:** answers are for reference only, from documents in force on 2026-12-14. This is not a SUNAT project.

## Documentation

| Document | What it has |
|---|---|
| [`docs/playbook.md`](docs/playbook.md) | How this RAG was built, phase by phase, with reusable prompts |
| [`docs/bitacora.md`](docs/bitacora.md) | Decisions, figures and mistakes, day by day (Spanish) |
| [`docs/corpus.md`](docs/corpus.md) | Documents, official links and validity (Spanish) |
| [`docs/extraction-report.md`](docs/extraction-report.md) | Extraction and OCR, page by page (Spanish) |
| `docs/exp-*.md` | Design and result of the larger experiments (Spanish) |
| [`eval/README.md`](eval/README.md) | Question sets and grading (Spanish) |

The images of this README are drawn from the published figures with `python -m scripts.readme_images`. The official documents
belong to their issuers.
