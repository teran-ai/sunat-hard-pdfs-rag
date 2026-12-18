# Project rules

- Repo language (as in peru-university-regulations-rag): English for code, tests, file names, commits, `README.md`
  and `docs/playbook.md`. Spanish for `README.es.md` and `docs/playbook.es.md` (mirrors: every change to the English
  file is made in its mirror too, in the same commit), `docs/corpus.md`, `docs/bitacora.md`,
  `docs/extraction-report.md`, `docs/exp-*.md`, `eval/README.md` and the study notes in `docs/notes/`.
  Evaluation questions and RAG answers: Spanish.
- 100% local. No external APIs.
- Never version `data/` (official PDFs, synthetic scans, anything derived from them). Sources: `docs/corpus.md`;
  links and sha256: `src/corpus.py`. Only exception (approved 18/12/2026): the crop of the synthetic scan of #5 that
  `scripts/export_web_scan.py` writes for the home page of the site.
- Reports and logs carry metrics and decisions, never excerpts of the documents.
  Only exception, `eval/`: quotes of at most 2 lines per question, with doc and page, as evidence of the
  expected answer; and `eval/results/` (dev set) and `eval/demo-results/` (demo set) may hold the LLM's full answers
  as evidence of the figures. Nothing of the blind set is published: no questions, no answers. The other
  exception, `web/data/` (public site, written only by `scripts/export_web.py`): questions, evidence and full answers of
  the dev and demo sets, and the retrieved passages, whole for the norms (#1, #2, #4, #5) and at most 300 characters
  per excerpt, with the link to the official PDF, for the guides (#6, #7, #8); no personal data. Of the blind set, only
  its figures and the sentence on B3 of the README. Every other report and log stays without excerpts.
- Commits in English, one per change. Push is done by a person.
- One experiment at a time; the default does not change without approval.
- Before changing something, inspect and show the data.
- Log entries in `docs/bitacora.md`: max 10 lines each, in Spanish.

## Commands (Git Bash, from the repo root)

```bash
.venv/Scripts/python -m scripts.download            # official PDFs -> data/raw/ (sha256-checked)
.venv/Scripts/python -m scripts.make_scans          # data/raw/ -> data/scanned/ (#2, #5; fixed seed)
TESSERACT_CMD="C:/Program Files/Tesseract-OCR/tesseract.exe" \
  .venv/Scripts/python -m scripts.extraction_report # -> docs/extraction-report.md
.venv/Scripts/python -m scripts.download_tokenizer  # bge-m3 tokenizer.json -> data/models/ (once, pinned)
TESSERACT_CMD="C:/Program Files/Tesseract-OCR/tesseract.exe" \
  .venv/Scripts/python -m scripts.chunk             # -> data/processed/chunks.jsonl
.venv/Scripts/python -m scripts.report_chunks         # summary + checks of the chunks (exit 1 if one fails)
HF_HUB_OFFLINE=1 .venv/Scripts/python -m src.index    # chunks -> Chroma (data/index/), pinned bge-m3
.venv/Scripts/python -m pytest -q tests/<affected test file>
.venv/Scripts/python -m scripts.export_web            # graded runs -> web/data/ (--check: only checks, no LLM)
.venv/Scripts/python -m scripts.readme_images         # web/data/ -> docs/img/ (run after each export_web)
# Public site (Next.js): web/CLAUDE.md
```
