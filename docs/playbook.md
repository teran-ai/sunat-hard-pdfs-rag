# Playbook

[Versión en español](playbook.es.md)

How the work on this RAG is done, step by step, and the working prompts that guided it, generalized so they can be
reused in another RAG. The log of what was done and decided, with the figures, is `docs/bitacora.md` (in Spanish).

## The phases

| Phase | What comes out | The gate to the next one |
|---|---|---|
| 1. Corpus | Official documents with a pinned sha256, and which ones are hard and why | The list is frozen, with its date |
| 2. Extraction | Text, columns, tables and OCR, measured against a reference | The numbers of the text survive; the tables were reviewed by hand |
| 3. Chunking | Chunks with their route and pages | The automatic checks pass and a person read a sample |
| 4. Baseline | One graded run with the configuration of the previous project | Every failed row has a layer |
| 5. Experiments | One change at a time, adopted or discarded with its figures | The remaining ideas only move noise |
| 6. Blind run | One run with everything frozen | None: nothing is tuned after it |
| 7. Demo set and site | Questions that can be published, with their failures | The exported data passes its checks |

## Ingestion

### Reading hard PDFs

1. **Keep a reference.** To measure OCR you need the exact text. Here the current documents all had a text layer, so two of
   them were rasterized (200 dpi, noise, slight rotation, fixed seed) and only the scan was indexed. Say they are synthetic
   wherever one is shown.
2. **Measure the numbers, not only the characters.** The scanned decree had a character error rate of 0.4% and had lost 26%
   of its numbers: `°` was read as `9`. In legal text, number recall is the figure that matters.
3. **Correct only what went through OCR**, with general rules and never on a text layer. Then validate on a scan that was not
   used to write the rule (here 93.5% → 97.1%, with 1 false correction) and write the false positive down.
4. **Columns are set per document** (`layout="columns"` in `src/corpus.py`), with no automatic detection.
5. **Tables are extracted apart** and removed from the text flow, so they come out neither twice nor broken. A table carries
   the paragraph that introduces it: two schedules were identical except for the dates.
6. **OCR is the last resort:** only for scans and pages without text. A text layer that exists is better than its OCR.
7. **If nothing fixes it, leave it open.** The header of the scanned schedule was not recovered by any option that kept the
   other scan intact. It is a known limitation, with a question in the development set that is expected to fail.

### Reviewing the chunks by hand

Size metrics do not see errors of meaning. A person read a sample of 40 chunks (tables, OCR, random and suspicious ones) and
found what no check had: cut titles, footnote numbers stuck to a law number, wrong routes. Each finding became a general rule
with a test, never a special case for one chunk.

### Personal data (a standard step)

Before chunking a new corpus, and again whenever a document changes:

1. Search the text of every page for personal data: labeled identity numbers (DNI), tax numbers of natural persons
   (RUC 10, which contains the DNI), e-mails and phones, and the names that go with them. Report document and page,
   never the values.
2. Audit everything versioned (every blob in the git history, spreadsheets read cell by cell) with a positive
   control: the same search must find the data in the source text. Audit in the form the data is stored in each
   artifact (text, ids, hashes), and run the positive control on that same artifact, not only on the source text:
   run logs that keep chunk ids, not texts, will never match a name (here a chunk with a name and a DNI reached the
   LLM's context in 7 of 8 runs while a text search of those logs found nothing).
3. Mask at the single point every chunk goes through, before counting tokens: regexes for the numbers, an explicit
   list per (document, page) for the names, with no heuristics. The list holds hashes, so the repository never holds
   the names. Placeholders: `[DNI]`, `[RUC 10]`, `[NOMBRE]`.
4. Add a check to the chunk report that exits 1 if anything is left, re-chunk, re-index, and verify with a run that
   the contexts do not change for questions that never used those pages.

Here: two worked examples in official guides held a person's name with a DNI or RUC 10 (2 chunks); nothing had
reached git. Design: `docs/exp-pii-masking.md` (in Spanish).

## Evaluation

### The development set

- `eval/dev-set.xlsx`: 18 questions written by hand and verified against the PDFs, frozen on 2026-12-15
  (`verified` = `CONGELADO`). It does not change while experiments run; a question that turns out ambiguous is noted in
  the log and fixed only in a later set.
- Mix of types: `guide`, `norm`, `table`, `table_ocr_expected_fail`, `calc`, `cross_doc`, `false_premise`, `partial`,
  `out_of_scope`. The `out_of_scope` and `partial` rows check that the system says what the sources do not cover.
- Each row has its expected answer, expected sources (`;` between sources, ` / ` between alternatives), an evidence
  quote of at most 2 lines with doc and page, and `must_say` / `must_not_say` terms. Column details: `eval/README.md`.
- No example in a system prompt may come from an expected answer of the set.
- A blind set, written apart and never used to tune, is run once at the end of the project. It is not versioned.
- The log and the commit messages do not describe the content of the blind set, only its state. The details of its
  writing and verification go in an unversioned note next to it (here `data/blind-set-notes.md`).

### One run

```bash
HF_HUB_OFFLINE=1 .venv/Scripts/python -m eval.run --label <name>
```

- One pass over the 18 questions with the default configuration of `src/config.py`: temperature 0, seed 42, a single
  process. The run stops if a prompt reaches 90 % of `num_ctx`, before the context is ever truncated.
- Output: `eval/results/<date>_<HHMM>_<label>.xlsx` (versioned) and `eval/runs/<date>_<HHMM>_<label>.jsonl` (not
  versioned). The sheet `summary` records models and revisions, retrieval, LLM, chunking, prompt and chunks sha256,
  package versions and the commit.

### Automatic checks (a help for grading, never the verdict)

| Check | What it measures |
|---|---|
| `retrieval_recall` | share of expected sources with a chunk in the context the LLM saw |
| `citation_recall` | share of expected sources the answer cites |
| `must_say` / `must_not_say` | key terms present / absent, in the full answer and in the LLM part alone |
| `coverage` | full / partial / none, against the coverage the row expects (abstention) |
| times, `prompt_tokens` | search and generation seconds, prompt size |

The comparator (`eval/compare.py`) ignores case, accents and spacing, lets a term end inside a word, and reads legal
numerals in parentheses with and without the figure. The console prints the checks by type and in total.

### Manual grade

- A person fills `Veredicto` (✅ correct / ⚠️ partial / ❌ wrong) and `Nota` in the sheet `results`. The headline figure
  of a run is that count, out of 18.

### Comparing an experiment with a graded run

- One variable at a time, behind a flag or argument that is off by default.
- `--base <graded.xlsx>` (alias `--compare`) marks each row whose full answer differs from the graded run
  (`cambió vs <name>`), and copies the verdict and note into the unchanged rows. Only the changed rows are graded.
- `python -m eval.show_changed --label <name> [--always <ids>]` prints those rows to grade: the base verdict and note,
  whether the context was the same as the base's (from `eval/runs/*.jsonl`), the question, the expected answer, and the
  new and base answers in full. `--always` adds rows to watch even if they did not change.
- **Noise floor:** the default run repeated with the same configuration changed 0 of 18 answers (2026-12-15). A changed
  answer therefore comes from the change under test, not from the LLM's variance. Repeat the measure if the model,
  Ollama or the hardware changes.
- The person decides adoption from the grades; the decision, with the figures of adopted and discarded options, goes to
  `docs/bitacora.md`, and the default in `src/config.py` changes only after it.

### Diagnosing a failed row

Find the layer before touching the prompt:
- extraction/chunking: the answer is not in any chunk, or is broken;
- dense retrieval: the chunk is not among the 50 candidates;
- reranking: it is a candidate but does not reach the top-k;
- generation: it reached the LLM and the answer is still wrong.

`scripts.diagnose_retrieval` gives each expected source's rank at every stage; `scripts.simulate_retrieval` tries
retrieval variants without the LLM.

### Measuring a retrieval change before running the LLM

- A change to retrieval is measured first without generating answers: `scripts.diagnose_retrieval` gives, for every
  expected source, its rank before and after (dense → reranker or fusion → reaches the context?), including the rows
  already graded correct. The run with the LLM is made only if the adoption criterion holds in retrieval.
- Equalize the side effects before comparing: turning the change on must change nothing else (for example, the extra
  chunks of the selection must be the same with and without query variants). A test proves that the change switched
  off gives exactly the previous result.
- Fix the parameter before measuring (for example, the weight of the original question in the fusion) and do not try
  other values on the same set: if it fails, it is discarded.

### Lessons

- Find the layer first: of the 7 failed rows of 2026-12-15, 4 were lost by the reranker, 2 were generation with the
  source in the context, 1 was extraction. A prompt does not fix a chunk that never reached the model.
- Losing the expected source does not mean a wrong answer (Q5 is correct without it); the retrieval criterion is
  stricter than the verdict.
- Query rewriting translated the owner's vocabulary into the norm's (expected sources in the context 11 → 15 of 19),
  but fusing several lists dropped the source of a correct row; discarded because of the fusion, not the translation.
- Identical runs can differ because the approximate dense index (HNSW) returns another top-50 in another process; the
  reranker was deterministic for the same candidates. Measure each stage across separate processes before blaming
  one, and with a small corpus prefer an exact dense search (a 297-chunk matrix product).

- Record the version of the runtime, not only of the model. Ollama updated itself between two runs and 8 of 18 answers
  changed with the same model digest and the same context. Automatic updates are now off and each run records the version.
- A correct fix may lower the score. Separating the footnote marks from the cells cost one row and was adopted, because the
  text it replaced was wrong. The opposite also happens: a row improved with a fix that had nothing to do with it.
- Stop when changes only shuffle answers. Three prompt rules changed 10, 11 and 12 of 18 answers and none was adopted:
  another one would have been overfitting to the development set.

### Moving a step from the model to the code

When the model has the data and fails at the operation, do not insist with the prompt. Here it had both tax rates in its
context and left one out. The steps (`src/calc.py`, design in `docs/exp-calc.md`, in Spanish):

1. Confirm it is a generation failure: the data must be in the context.
2. Write a closed catalogue of calculations, from the norm and the development set. Never from the blind set.
3. Each parameter points to the chunk that states it, and a check fails if that chunk stops saying it.
4. With no match, the prompt is byte for byte the previous one. That way only the target rows can change.

### The blind run

1. Write the plan first and get it approved: what is frozen (commit, sha256 of chunks, prompt and set, model digest, runtime
   version), the checks before running, and the only reason to repeat it, a technical failure.
2. Run it once. Grade it with the same criterion as the development set, reading the answer before the automatic checks.
3. Publish the totals and the table by type, with the caveats: here the set had been read to verify it and to design the
   calculation, so it is not fully blind.
4. Change nothing afterwards to improve it. From that moment it is no longer blind.

### A set that can be published

The blind set cannot be shown, and the development set flatters the system. For the site, 22 new questions were written from
the PDFs, without asking the system. `scripts/check_overlap.py` flags the ones too close to another set, and
`scripts/check_evidence.py` looks for each quote on its page. They ran once, with the system frozen, and everything was
published: the failures too. It is reported apart and never added to the others.

### Working prompts (evaluation)

Prompts that guided this phase, generalized. Placeholders in `<angle brackets>`.

**Diagnose the failed rows of a graded run**

```
Diagnose the <wrong> and <partial> rows of the last graded run <results file>. For each one:
- was the expected source among the <N> dense candidates? in the top-<k> after the reranker? in the context the
  model saw?
- classify it: extraction/chunking, retrieval, reranking or generation failure;
- show the chunk that should have come and the one that came instead.
Give me a table id | type | where it fails | evidence | fix hypothesis. Do not fix anything yet.
Then propose one experiment, the one that attacks most failures, with its adoption criterion written before
seeing results, and log it.
```

**Run one experiment against a graded run**

```
Experiment <name>. Conditions:
1. One change only: <change>, with its value fixed now; if it fails, it is discarded, not tuned.
2. Everything else equal (<prompt, selection, k, caps>); a test shows that switched off it gives today's result.
3. Adoption criterion, unchanged: <at least N of the target rows improve>, <no correct row loses its source>,
   <out-of-scope rows stay correct>.
4. Report the before/after table of every expected source, including the rows graded correct.
5. If it passes in retrieval, run the LLM with --label <name> --compare <graded run>; I grade only the changed rows.
6. If it fails, log it as discarded with its cause, and propose the next experiment without implementing it.
```

**Plan a single run that cannot be repeated**

```
Write the plan of the <blind/demo> run. Do not run anything yet. Include:
1. What is frozen, with its version or sha256: code, chunks, prompt, question set, models, runtime.
2. The checks before running; if one fails, it is not run.
3. The only reason to repeat it: a technical failure, written down. Never the content of an answer.
4. How it is graded and what gets published. Do not quote the questions in the plan.
Wait for my approval, and then for my go-ahead after the checks.
```

## Publishing

### The site

- **Static, with pregenerated answers.** The system needs a GPU; the site does not. A fixed notice says that visitors cannot
  ask their own questions.
- **The site does not write figures.** `scripts/export_web.py` takes them from the graded workbooks, without the LLM, so each
  verdict belongs to that exact text. The build fails if the data does not add up.
- **Decide what can be shown before exporting.** Norms go whole; guides, as excerpts of at most 300 characters with a link to
  the official PDF. A name in running text was found at this step: look for personal data again in what is published.
- **Show the failures first.** The question of the site is where the answer gets lost, and each failure has its layer.
- **Its own identity.** Reusing the style of the previous project made it look like a copy. What made it distinct was drawing
  the real object: the scan, the boxes of the OCR and the wrong answer they lead to.

### Deploying

`pnpm dlx vercel --prod` from `web/`. The Hobby plan does not deploy private repos of an organization, so the repo is not
connected and a merge does not update the site. Afterwards, check the public address: pages, share image, phone and both
themes.

### The images of the README

`.venv/Scripts/python -m scripts.readme_images` draws them from `web/data/`, in two languages and two themes. A test fails
if they no longer match the data. Run it after each export.
