# Evaluation

`dev-set.xlsx` holds the development set: 18 questions, frozen on 2026-12-15 (`verified` = `CONGELADO`). It is not
changed while experiments run.

| Column | Content |
|---|---|
| `id`, `question`, `type` | Row number, question in Spanish, kind of question |
| `expected_answer` | Expected answer, in a few lines |
| `expected_sources` | `;` between sources, ` / ` between alternatives that count as one: `DL 1269 art. 5`, `Carpeta RMT p. 3`, `Carpeta RMT p. 15-16`, `RS 281-2022 Anexo I` (whole document). Resolved to chunks by `eval.compare.find` |
| `evidence` | Quote of at most 2 lines, with doc and page, behind the expected answer (the only place with excerpts) |
| `must_say`, `must_not_say` | Terms separated by ` \| `; alternatives inside a term by ` / ` |

## Comparator rules (`eval/compare.py`)

- Case, accents and spacing are ignored.
- A term must start at a word start and may end inside a word (`cerrad` finds "cerrada").
- Legal numerals in parentheses ("dos (2) años") are read with and without the figure.
- The checks are a help for the manual grade, never the verdict.

## Running

```bash
HF_HUB_OFFLINE=1 .venv/Scripts/python -m eval.run --label baseline
```

Writes `eval/runs/<date>_<label>.jsonl` (not versioned) and `eval/results/<date>_<label>.xlsx` (versioned). The
verdict (✅/⚠️/❌) and the note are written by hand in the sheet `results`.
