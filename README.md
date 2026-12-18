# sunat-hard-pdfs-rag

[Versión en español](README.es.md)

Local RAG over hard-to-parse SUNAT PDFs (tables, scanned docs, multi-column layouts) — evaluated with a hand-graded question set. 100% local with Ollama.

## Installation

Python 3.14, Tesseract with Spanish, and Ollama with `gemma4:26b`.

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
```

**torch: GPU or CPU.** `requirements.txt` pulls torch from PyPI, which on Windows is the CPU-only build. It works, only
slower. For an NVIDIA GPU, install the CUDA build; pinning `torch==2.15.0` alone is not enough, because pip treats the
installed `+cpu` build as satisfying it:

```bash
.venv/Scripts/python -m pip install "torch==2.15.0+cu134" --index-url https://download.pytorch.org/whl/cu134
.venv/Scripts/python -c "import torch; print(torch.__version__, torch.cuda.is_available())"   # 2.15.0+cu134 True
```

The embedding model and the reranker are read at the revisions pinned in `src/config.py`.

## Results

Hand-graded with the same criterion on the three sets: ✅ correct, ⚠️ partial, ❌ wrong. A missing or wrong citation does not
change the verdict; it is counted apart.

| Set | n | ✅ | ⚠️ | ❌ |
|---|---|---|---|---|
| Blind set, run once with the system frozen (2026-12-17) | 15 | 9 | 4 | 2 |
| Dev set, used to tune the system | 18 | 12 | 3 | 3 |
| Demo set, run once with the system frozen (2026-12-18); **not blind** | 22 | 17 | 1 | 4 |

The demo set is reported apart and not added to the others: whoever wrote it already knew the corpus, the dev set and the
failures of the system. It is published in full: questions in `eval/demo-set.xlsx`, answers in
`eval/demo-results/` and plan in `docs/plan-demo-set.md` (in Spanish).

Blind set by type:

| Type | n | ✅ | ⚠️ | ❌ | Citation error |
|---|---|---|---|---|---|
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
- **Limits:** the blind set was read to verify it and to design the calculation step, so it is not fully blind. n is
  small: types with 1 or 2 rows support no conclusion. It is a single run of a system that is sensitive to small prompt
  changes. The questions are not published.
- Details: `docs/plan-blind-run.md` (in Spanish).

## Public site

`web/` holds a static site (Next.js) with the questions, the answers, the failures by layer and the experiments. See
`web/README.md`.

## Known limitations

- **False premises, generation (3 rows):** it does not correct the premise although the source is in the context. In Q7 (dev set) and Q19 (demo set) it answers that the documents do not cover the question; in Q20 (demo set) it answers as if the premise were true. Of the 4 questions of this type in the three sets, only the blind set's was correct.
- **`cartilla-2025-0016`, chunking:** the chunk ends at the sentence that introduces a list, and the next one starts the list without it.
- **B3 (blind set), generation:** it presents a repealed article as in force, although the passage it received states the repeal.
