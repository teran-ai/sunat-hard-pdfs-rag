# Playbook

How the work on this RAG is done, step by step. The log of what was done and decided is `docs/bitacora.md`.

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
- **Noise floor:** the default run repeated with the same configuration changed 0 of 18 answers (2026-12-15). A changed
  answer therefore comes from the change under test, not from the LLM's variance. Repeat the measure if the model,
  Ollama or the hardware changes.
- The person decides adoption from the grades; the decision, with the figures of adopted and discarded options, goes to
  `docs/bitacora.md`, and the default in `src/config.py` changes only after it.

### Diagnosing a failed row

Find the layer before touching the prompt: extraction/chunking (the answer is not in any chunk, or is broken), dense
retrieval (the chunk is not among the 50 candidates), reranking (it is a candidate but does not reach the top-k), or
generation (it reached the LLM and the answer is still wrong). `scripts.diagnose_retrieval` gives each expected source's
rank at every stage; `scripts.simulate_retrieval` tries retrieval variants without the LLM.
