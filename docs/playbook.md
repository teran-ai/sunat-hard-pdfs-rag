# Playbook

[Versión en español](playbook.es.md)

How the work on this RAG is done, step by step, and the working prompts that guided it, generalized so they can be
reused in another RAG. The log of what was done and decided, with the figures, is `docs/bitacora.md` (in Spanish).

## Ingestion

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
