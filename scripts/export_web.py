"""Export the data of the public site: web/data/*.json (docs/plan-web-export.md). No LLM, no Ollama.

    .venv/Scripts/python -m scripts.export_web            # writes web/data, then checks it
    .venv/Scripts/python -m scripts.export_web --check    # only checks web/data (exit 1 if anything fails)

The answers are the graded ones: text, verdict and expected answer come from the workbook of each run (RUNS) and the
chunk ids from its local .jsonl, whose text must be the same. Notes and failure layers come only from
eval/public-notes.csv; the "Nota" column of the workbooks is internal and is never copied.

Passages: the norms go whole; of the guides (GUIDES) only excerpts of at most EXCERPT_CHARS, centred on the evidence of
the row when the passage has it. Of the blind set: its figures and one sentence of README.es.md.

It runs only where data/, eval/runs/ and the blind set are: without them the check fails instead of passing.
"""
import argparse
from collections import Counter
import csv
from datetime import date
import hashlib
import json
from pathlib import Path
import re
import sys

from openpyxl import load_workbook
import pdfplumber

from eval.compare import normalize
from eval.run import git_commit
from scripts.check_evidence import quotes
from src import pii
from src.config import CHUNKS_PATH, ROOT, TOP_K, utf8_console
from src.corpus import DOCS, by_num
from src.index import load_chunks
from src.tables import data_tables

SCHEMA_VERSION = 1
OUT_DIR = ROOT / "web" / "data"
RUNS = {  # set → (graded workbook, record of the same run)
    "dev": (ROOT / "eval/results/2026-12-17_1210_definition-terms.xlsx",
            ROOT / "eval/runs/2026-12-17_1210_definition-terms.jsonl"),
    "demo": (ROOT / "eval/demo-results/2026-12-18_0926_demo.xlsx", ROOT / "eval/runs/2026-12-18_0926_demo.jsonl"),
}
NOTES_PATH = ROOT / "eval" / "public-notes.csv"
EXPERIMENTS_PATH = ROOT / "eval" / "experiments.csv"
LOG_PATH = ROOT / "docs" / "bitacora.md"
README_PATH = ROOT / "README.es.md"
BLIND_SET = ROOT / "eval" / "blind-set.xlsx"
BLIND_RESULTS = ROOT / "eval" / "blind-results"

VERDICTS = {"✅": "ok", "⚠️": "partial", "❌": "fail"}
LAYERS = ("extraction", "chunking", "retrieval", "generation")
GUIDES = frozenset({"carpeta-rmt", "cartilla-2025", "caso-rmt"})
EXCERPT_CHARS = 300
MIN_PART = 8            # characters of a quote part worth centring on
MIN_PREFIX = 12         # a part broken by a table cell is located by its beginning: this many characters and
PREFIX_SHARE = 0.6      # this share of it
MIN_PRIVATE = 25        # shorter private texts ("Fuera de corpus") identify nothing

CAVEATS = {
    "dev": "Se usó para ajustar el sistema.",
    "demo": "No es ciego: lo escribió quien ya conocía el corpus, el dev-set y los fallos del sistema. Una sola corrida.",
    "blind": "Una sola corrida con el sistema congelado. Sus preguntas no se publican. Se leyó para verificarlo y para "
             "diseñar el cálculo, así que no es del todo ciego.",
}
# README.es.md, run of 2026-12-17: type → (ok, partial, fail, citation errors). Figures only.
BLIND = {"calc": (0, 1, 0, 0), "false_premise": (1, 0, 0, 0), "guide": (2, 2, 0, 1), "norm": (3, 0, 1, 0),
         "out_of_scope": (2, 0, 0, 0), "partial": (0, 1, 1, 0), "table": (1, 0, 0, 0)}
BLIND_SENTENCE_RX = re.compile(r"^- (\*\*Fallo más grave \(B3.*?derogación\.)", re.MULTILINE | re.DOTALL)

# Page "PDF difíciles": figures with the place they come from. The export fails if the anchor is no longer there.
REPORT, LOG, NOTEBOOK = "docs/extraction-report.md", "docs/bitacora.md", "docs/notes/playbook.md"
PROBLEMS = (
    {"id": "ocr-numbers", "title": "El OCR cambia números de artículo",
     "problem": "Lee el ° como 9: «artículo 85°» sale «artículo 859». El error por carácter es de solo 0,4 %.",
     "fix": "Reponer el ° después de «artículo», solo en texto que pasó por OCR.",
     "metric": "Números del original que se conservan (#2)", "before": "74,0 %", "after": "97,6 %",
     "validation": "En un escaneado no visto (#1): 93,5 % → 97,1 %, con 1 reemplazo falso.",
     "source": REPORT, "anchors": ("74,0 % (91/123) sin corrección → 97,6 % (120/123)",
                                   "93,5 % (130/139) sin corrección → 97,1 % (135/139)")},
    {"id": "columns", "title": "Páginas a varias columnas",
     "problem": "La lectura de lado a lado intercala dos normas distintas.",
     "fix": "Recortar cada columna y leerla entera, por documento.",
     "metric": "Continuidad del texto (#3, documento de prueba que no se indexa)", "before": "46,5 %",
     "after": "90,3 %", "validation": None, "source": "docs/exp-columns.md",
     "anchors": ("| Por defecto | 46,5 % |", "| Por columnas | 90,3 % |")},
    {"id": "tables", "title": "Tablas sin su contexto",
     "problem": "Dos cronogramas son idénticos salvo las fechas; a quién aplica cada uno está en el párrafo de arriba.",
     "fix": "Cada tabla se extrae aparte y lleva el párrafo que la introduce, aunque esté lejos.",
     "metric": "Veredicto de la Q5 del dev-set", "before": "❌", "after": "✅",
     "validation": "3 tablas ganan su contexto; las demás no cambian.", "source": LOG,
     "anchors": ("**Q5 ❌ → ✅:**", "Pasan 3 tablas, todas del #7")},
    {"id": "cell-notes", "title": "Notas al pie dentro de las celdas",
     "problem": "El número de la nota se pega a la palabra o a la cifra; en un caso alteraba un número de ley.",
     "fix": "Separar el dígito pequeño y elevado también dentro de las tablas.",
     "metric": "Llamadas a notas pegadas (en 6 tablas)", "before": "7", "after": "0",
     "validation": "El puntaje bajó (12 · 3 · 3 → 12 · 2 · 4) y se adoptó igual, por ser correcto.", "source": LOG,
     "anchors": ("7 llamadas en 6 tablas", "Cambian solo los 7 chunks previstos")},
    {"id": "definitions", "title": "Definiciones en dos columnas",
     "problem": "La segunda línea del término se leía dentro de la definición de al lado.",
     "fix": "Esa línea vuelve a su término.",
     "metric": "Fragmentos con la definición mezclada", "before": "2", "after": "0",
     "validation": "El puntaje subió por la Q16, pero no es mérito del arreglo.", "source": LOG,
     "anchors": ("Cambian solo `dl1269-0003` y `rs386-0007`", "no es mérito del arreglo")},
)
STAR_ROWS = {"dev-11": ("ENERO", "6 y 7"), "demo-11": ("DICIEMBRE", "8 y 9")}


# ---------------------------------------------------------------- sources

def load_notes(path: Path = NOTES_PATH) -> dict[str, dict]:
    """"demo-11" → {"note", "layer"}."""
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f, delimiter=";"))
    out = {f"{r['set']}-{r['id']}": {"note": r["note"] or None, "layer": r["layer"] or None} for r in rows}
    if len(out) != len(rows):
        raise ValueError("public-notes.csv: a row is repeated")
    if bad := [k for k, v in out.items() if v["layer"] and v["layer"] not in LAYERS]:
        raise ValueError(f"public-notes.csv: unknown layer in {bad}")
    return out


def load_run(workbook: Path, record: Path) -> tuple[dict, list[tuple[dict, dict]]]:
    """(meta of the run, [(row of the graded workbook, record)]). Both must hold the same answers."""
    head, *rows = load_workbook(workbook, read_only=True)["results"].iter_rows(values_only=True)
    graded = [dict(zip(head, r)) for r in rows if r[0] is not None]
    first, *lines = [json.loads(line) for line in open(record, encoding="utf-8")]
    records = {str(r["id"]): r for r in lines}
    if len(graded) != len(records):
        raise ValueError(f"{workbook.name}: {len(graded)} rows, {len(records)} records")
    for g in graded:
        if records[str(g["id"])]["text"] != g["answer (full)"]:
            raise ValueError(f"{workbook.name}: the answer of row {g['id']} is not the one of {record.name}")
        if g["Veredicto"] not in VERDICTS:
            raise ValueError(f"{workbook.name}: row {g['id']} is not graded")
    return first["meta"], [(g, records[str(g["id"])]) for g in graded]


def load_experiments(path: Path = EXPERIMENTS_PATH, log: Path = LOG_PATH) -> list[dict]:
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f, delimiter=";"))
    headings = {line[3:].strip() for line in open(log, encoding="utf-8") if line.startswith("## ")}
    if missing := [r["id"] for r in rows if r["log_heading"] not in headings]:
        raise ValueError(f"experiments.csv: log_heading not found in {log.name} for {missing}")
    return rows


def blind_sentence(path: Path = README_PATH) -> str:
    """The sentence on B3, word for word (only the line breaks of the README go)."""
    m = BLIND_SENTENCE_RX.search(path.read_text(encoding="utf-8"))
    if not m:
        raise ValueError(f"{path.name}: the sentence on B3 is not there")
    return " ".join(m.group(1).split())


# ---------------------------------------------------------------- passages

# "la señora <name>": the guides' worked examples name people in running text, which src/pii.py does not cover. Masked
# here and not in src/, so the chunks the graded answers came from do not change.
TITLED_NAME_RX = re.compile(r"(\b(?:[Ss]eñor(?:a|ita)?|[Dd]on|[Dd]oña|[DS]ra?\.|Srta\.)\s+)"
                            r"((?:[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+|[A-ZÁÉÍÓÚÑ]{2,})(?:\s+(?:[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+|[A-ZÁÉÍÓÚÑ]{2,}))*)")


def body(chunk: dict) -> str:
    """The text without its first line, the route, which is exported apart, and with no "señora <name>"."""
    first, _, rest = chunk["text"].partition("\n")
    return TITLED_NAME_RX.sub(rf"\1{pii.NAME_MARK}", rest if first.startswith(chunk["route"]) else chunk["text"])


def _squashed(text: str) -> tuple[str, list[int]]:
    """text without case, accents, spaces, cell bars nor note calls, and the position of each character in text."""
    skip = {i for m in re.finditer(r"\[\^[^\]]*\]", text) for i in range(*m.span())}
    out, at = [], []
    for i, ch in enumerate(text):
        if i in skip or ch.isspace() or ch == "|":
            continue
        for c in normalize(ch):
            out.append(c)
            at.append(i)
    return "".join(out), at


def _locate(part: str, flat: str) -> tuple[int, int] | None:
    """(start, length) of a squashed quote part, or of its beginning when a table cell breaks it."""
    for n in range(len(part), max(MIN_PREFIX, int(len(part) * PREFIX_SHARE)) - 1, -1):
        if (i := flat.find(part[:n])) >= 0:
            return i, n
    return (flat.find(part), len(part)) if part in flat else None


def evidence_span(text: str, evidence: str | None) -> tuple[int, int] | None:
    """Where text has the evidence of a row: all the parts found if they fit in an excerpt, else the first one."""
    flat, at = _squashed(text)
    parts = [p.replace("|", "") for _, ps in quotes(evidence or "") for p in ps]
    found = [f for p in parts if len(p) >= MIN_PART and (f := _locate(p, flat))]
    if not found:
        return None
    spans = [(at[i], at[i + n - 1] + 1) for i, n in found]
    a, b = min(s[0] for s in spans), max(s[1] for s in spans)
    return (a, b) if b - a <= EXCERPT_CHARS - 4 else spans[0]


def excerpt(text: str, span: tuple[int, int] | None = None, limit: int = EXCERPT_CHARS) -> str:
    """At most limit characters, cut at spaces: centred on span, or from the start."""
    text = text.strip() if span is None else text
    if len(text) <= limit:
        return text.strip()
    room = limit - 4                                     # "… " and " …"
    a, b = span or (0, 0)
    b = min(b, a + room)
    start = max(0, min(a - (room - (b - a)) // 2, len(text) - room)) if span else 0
    end = min(len(text), start + room)
    if start and (cut := re.search(r"\s", text[start:a])):
        start += cut.end()
    if end < len(text) and (cut := re.search(r"\s\S*$", text[b:end])):
        end = b + cut.start()
    return ("… " if start else "") + text[start:end].strip() + (" …" if end < len(text) else "")


def page_url(chunk: dict) -> str:
    return f"{by_num(chunk['num']).url}#page={chunk['page_start']}"


def chunk_entry(chunk: dict, citation: str) -> dict:
    guide, text = chunk["doc_id"] in GUIDES, body(chunk)
    shown = excerpt(text) if guide else text.strip()
    return {"chunk_id": chunk["chunk_id"], "doc_id": chunk["doc_id"], "citation": citation, "route": chunk["route"],
            "page": chunk["page_start"], "page_end": chunk["page_end"], "kind": chunk["kind"],
            "ocr": chunk["source"] == "ocr", "url": page_url(chunk), "text": shown,
            "excerpt": guide and shown != text.strip()}


# ---------------------------------------------------------------- files

def question_record(name: str, graded: dict, rec: dict, notes: dict[str, dict], chunks: dict[str, dict]) -> dict:
    key, verdict = f"{name}-{graded['id']}", VERDICTS[graded["Veredicto"]]
    note = notes.get(key, {"note": None, "layer": None})
    if (verdict != "ok") != bool(note["layer"]):
        raise ValueError(f"{key} is {verdict}: public-notes.csv must {'give its' if verdict != 'ok' else 'not give a'} layer")
    retrieved = []
    for i, x in enumerate(rec["retrieved"], 1):
        chunk = chunks[x["chunk_id"]]
        span = evidence_span(body(chunk), graded["evidence"]) if chunk["doc_id"] in GUIDES else None
        retrieved.append({"rank": i, "label": x["label"], "chunk_id": x["chunk_id"], "score": x["score"],
                          "cited": x["cited"], "extra": i > TOP_K,
                          "excerpt": excerpt(body(chunk), span) if span else None})
    c = rec["checks"]
    return {
        "key": key, "set": name, "id": int(graded["id"]), "type": graded["type"], "question": graded["question"],
        "expected_answer": graded["expected_answer"],
        "expected_sources": [s.strip() for s in (graded["expected_sources"] or "").split(";") if s.strip()],
        "evidence": graded["evidence"], "answer": rec["text"], "coverage": rec["coverage"],
        "citations": [{"citation": x["citation"], "chunk_id": x["chunk_id"], "url": page_url(chunks[x["chunk_id"]])}
                      for x in rec["retrieved"] if x["cited"]],
        "retrieved": retrieved,
        "checks": {k: c[k] for k in ("failed", "retrieval_recall", "citation_recall", "sources_not_retrieved",
                                     "coverage_ok")},
        "verdict": verdict, "citation_error": {"sí": True, "no": False}.get(graded.get("Error de cita")), **note,
        "timings": {"search_s": rec["t_search"], "generate_s": rec["t_generate"]},
        "prompt_tokens": rec["prompt_tokens"],
    }


def tally(verdicts: list[str]) -> dict:
    c = Counter(verdicts)
    return {"questions": len(verdicts), "ok": c["ok"], "partial": c["partial"], "fail": c["fail"]}


def evaluation(questions: list[dict]) -> dict:
    """The three sets apart; there is no total of them on purpose."""
    out = {}
    for name in RUNS:
        of_set = [q for q in questions if q["set"] == name]
        errors = [q["citation_error"] for q in of_set]
        out[name] = tally([q["verdict"] for q in of_set]) | {
            "citation_errors": None if None in errors else sum(errors), "caveat": CAVEATS[name],
            "by_type": {t: tally([q["verdict"] for q in of_set if q["type"] == t])
                        for t in sorted({q["type"] for q in of_set})},
            "by_layer": dict(sorted(Counter(q["layer"] for q in of_set if q["layer"]).items()))}
    by_type = {t: {"questions": a + b + c, "ok": a, "partial": b, "fail": c, "citation_errors": e}
               for t, (a, b, c, e) in BLIND.items()}
    out["blind"] = {k: sum(v[k] for v in by_type.values())
                    for k in ("questions", "ok", "partial", "fail", "citation_errors")} | {
        "caveat": CAVEATS["blind"], "by_type": by_type, "worst_failure": blind_sentence()}
    return out


def schedule_row(month: str) -> dict[str, str]:
    """Column → cell of one month in the digital original of #5."""
    with pdfplumber.open(by_num(5).raw_path) as pdf:
        row = next(r for t in pdf.pages[0].extract_tables() for r in t if r[0] == month)
    columns = ("0", "1", "2 y 3", "4 y 5", "6 y 7", "8 y 9", "Buenos Contribuyentes y UESP")
    cells = [" ".join(c.split()) for c in row[1:] if c]
    if len(cells) != len(columns):
        raise ValueError(f"#5, {month}: {len(cells)} cells")
    return dict(zip(columns, cells))


def star_case(chunks: dict[str, dict]) -> list[dict]:
    """The row each Q11 asks for, as printed and as the OCR left it."""
    out = []
    for key, (month, column) in STAR_ROWS.items():
        cells = schedule_row(month)
        days = [re.sub(r"\D.*", "", c) for c in cells.values()]
        due = re.search(r"día hábil de (\w+)", cells[column]).group(1)
        read = re.compile(r"\W{1,4}".join(rf"{d}\* día hábil de {due}" for d in days))
        hits = [(c["chunk_id"], m.group()) for c in chunks.values() if c["doc_id"] == "rs281-a1"
                for m in [read.search(" ".join(c["text"].split()))] if m]
        if len(hits) != 1:
            raise ValueError(f"#5, {month}: the OCR row is in {len(hits)} chunks")
        out.append({"key": key, "month": month, "column": column, "original": cells, "expected": cells[column],
                    "ocr_chunk_id": hits[0][0], "ocr_text": hits[0][1]})
    return out


def hard_pdfs(chunks: dict[str, dict]) -> dict:
    for p in PROBLEMS:
        text = (ROOT / p["source"]).read_text(encoding="utf-8")
        if lost := [a for a in p["anchors"] if a not in text]:
            raise ValueError(f"{p['id']}: not in {p['source']}: {lost}")
    return {
        "problems": [{k: v for k, v in p.items() if k != "anchors"} for p in PROBLEMS],
        "star_case": {"title": "La misma tabla escaneada, dos fallos distintos", "doc_id": "rs281-a1",
                      "problem": "El OCR lee las siete fechas de cada fila, pero pierde la cabecera con los dígitos del "
                                 "RUC: nada dice qué fecha es de cada columna. Ninguna opción de OCR probada la "
                                 "recupera sin empeorar el otro escaneado.",
                      "number_recall": "92,3 %", "rows": star_case(chunks)},
    }


def build(notes: dict[str, dict]) -> dict[str, object]:
    chunks = {c["chunk_id"]: c for c in load_chunks()}
    metas, questions, citations = {}, [], {}
    for name, (workbook, record) in RUNS.items():
        metas[name], pairs = load_run(workbook, record)
        for graded, rec in pairs:
            questions.append(question_record(name, graded, rec, notes, chunks))
            citations |= {x["chunk_id"]: x["citation"] for x in rec["retrieved"]}
    if unknown := set(notes) - {q["key"] for q in questions}:
        raise ValueError(f"public-notes.csv: no such question: {sorted(unknown)}")
    same = ("embedding_model", "reranker", "retrieval", "dense_search", "llm", "ollama", "prompt", "chunks")
    if diff := [k for k in same if metas["dev"][k] != metas["demo"][k]]:
        raise ValueError(f"the runs do not share {diff}")
    if hashlib.sha256(CHUNKS_PATH.read_bytes()).hexdigest()[:12] not in metas["demo"]["chunks"]:
        raise ValueError("chunks.jsonl is not the one of the runs")
    star = hard_pdfs(chunks)
    citations |= {r["ocr_chunk_id"]: citations.get(r["ocr_chunk_id"], "(R.S. 281-2022/SUNAT, Anexo 1, p. 1)")
                  for r in star["star_case"]["rows"]}
    per_doc = Counter(c["doc_id"] for c in chunks.values())
    meta = {
        "schema_version": SCHEMA_VERSION, "generated_on": date.today().isoformat(), "commit": git_commit(),
        "config": {k: metas["demo"][k] for k in same},
        "runs": {n: {"workbook": RUNS[n][0].relative_to(ROOT).as_posix(), "date": m["date"], "commit": m["commit"]}
                 for n, m in metas.items()},
        "excerpt_chars": EXCERPT_CHARS, "chunks_total": len(chunks), "chunks_published": len(citations),
        "corpus": [{"num": d.num, "doc_id": d.doc_id, "title": d.title, "url": d.url, "pages": d.pages,
                    "indexed": d.role == "indexable", "scanned": d.scanned, "columns": d.layout == "columns",
                    "chunks": per_doc[d.doc_id], "excerpt_only": d.doc_id in GUIDES} for d in DOCS],
    }
    return {"meta.json": meta, "questions.json": questions,
            "chunks.json": {i: chunk_entry(chunks[i], citations[i]) for i in sorted(citations)},
            "evaluation.json": evaluation(questions), "experiments.json": load_experiments(), "hard-pdfs.json": star}


def write(files: dict[str, object], out_dir: Path = OUT_DIR) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, data in files.items():
        (out_dir / name).write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8",
                                    newline="\n")


# ---------------------------------------------------------------- checks

def strings(data, path: str = "") -> list[tuple[str, str]]:
    """(place, text) of every string of a JSON value, keys of objects included."""
    if isinstance(data, str):
        return [(path, data)]
    if isinstance(data, dict):
        return [s for k, v in data.items() for s in [(path, str(k)), *strings(v, f"{path}.{k}")]]
    if isinstance(data, list):
        return [s for i, v in enumerate(data) for s in strings(v, f"{path}[{i}]")]
    return []


def _flat(text: str) -> str:
    return re.sub(r"\s+", "", normalize(text))


def _cells(path: Path, sheet: str | None, columns: tuple[str, ...]) -> list[tuple[str, str]]:
    """("<row id> <column>", text) of some columns of a workbook."""
    wb = load_workbook(path, read_only=True)
    head, *rows = (wb[sheet] if sheet else wb.active).iter_rows(values_only=True)
    at = {c: head.index(c) for c in columns}
    return [(f"{r[0]} {c}", str(r[i])) for r in rows if r[0] is not None for c, i in at.items() if r[i]]


def private_texts(blind_set: Path = BLIND_SET, blind_results: Path = BLIND_RESULTS) -> list[tuple[str, str]]:
    """(id and column, squashed text) of the blind set: questions, expected answers, evidence cells, notes and every
    line of the LLM's answers. Left out: short texts and those the public sets also have (the closing notice)."""
    if not blind_set.exists() or not (results := sorted(blind_results.glob("*.xlsx"))):
        raise FileNotFoundError("the blind set or its results are missing: the leak check cannot run")
    found = _cells(blind_set, None, ("question", "expected_answer", "evidence"))
    for path in results:
        found += [(where, line) for where, text in _cells(path, "results", ("answer (full)", "answer (LLM only)", "Nota"))
                  for line in text.splitlines()]
    public = "\n".join(_flat(t) for book, _ in RUNS.values()
                       for _, t in _cells(book, "results", ("question", "expected_answer", "evidence", "answer (full)")))
    out = {(where, flat) for where, text in found if len(flat := _flat(text)) >= MIN_PRIVATE and flat not in public}
    return sorted(out)


def find_leaks(files: dict[str, object], texts: list[tuple[str, str]]) -> list[str]:
    """"file: blind row and column" of every private text found. Never the text. The lines of the LLM's answers are not
    looked for in chunks.json: it holds only official text, and an answer that quotes a norm repeats it."""
    flat = {name: "\n".join(_flat(t) for _, t in strings(data)) for name, data in files.items()}
    return [f"{name}: blind {where}" for name, content in flat.items() for where, text in texts
            if text in content and not (name == "chunks.json" and " answer (" in where)]


def names_in_tables() -> set[str]:
    """Every person's name in a name column of the official PDFs, squashed (pii.table_names, by structure)."""
    out = set()
    for doc in (d for d in DOCS if d.doc_id in GUIDES):
        with pdfplumber.open(doc.raw_path) as pdf:
            for page in pdf.pages:
                if pii.NAME_HEADER_RX.search(" ".join((page.extract_text() or "").split())):
                    out |= {_flat(n) for t in data_tables(page) for n in pii.table_names(t.rows)}
    return out


def find_personal_data(files: dict[str, object], names: set[str]) -> list[str]:
    """"file place: kind" of every personal datum in any string: DNI, RUC 10, the listed names of any document, the
    names of the tables and "señora <name>". Never the datum."""
    listed = {("any", 0): [t for targets in pii.NAMES.values() for t in targets]}
    out = []
    for name, data in files.items():
        for place, text in strings(data):
            if pii.leftovers(text, "any", [0], listed):
                out.append(f"{name} {place}: DNI, RUC 10 or a listed name")
            if TITLED_NAME_RX.search(text):
                out.append(f"{name} {place}: a name after a title")
            if any(n in _flat(text) for n in names):
                out.append(f"{name} {place}: a name of a table")
    return out


def find_long_excerpts(files: dict[str, object]) -> list[str]:
    chunks = files["chunks.json"]
    out = [i for i, c in chunks.items() if c["doc_id"] in GUIDES and len(c["text"]) > EXCERPT_CHARS]
    return out + [f"{q['key']} {x['chunk_id']}" for q in files["questions.json"] for x in q["retrieved"]
                  if x["excerpt"] and len(x["excerpt"]) > EXCERPT_CHARS]


def read(out_dir: Path = OUT_DIR) -> dict[str, object]:
    return {p.name: json.loads(p.read_text(encoding="utf-8")) for p in sorted(out_dir.glob("*.json"))}


def check(files: dict[str, object], expected: dict[str, object]) -> dict[str, list[str]]:
    """check → problems. expected: what build() gives now; only the date and the commit may differ."""
    def stable(name, data):
        return {k: v for k, v in data.items() if k not in ("generated_on", "commit")} if name == "meta.json" else data

    differ = [n for n in sorted(expected.keys() | files.keys())
              if n not in files or n not in expected or stable(n, files[n]) != stable(n, expected[n])]
    if differ:
        return {"same as the graded runs and their sources": differ}
    used = {x["chunk_id"] for q in files["questions.json"] for x in q["retrieved"]}
    return {
        "same as the graded runs and their sources": [],
        "40 questions (18 dev, 22 demo)": [] if Counter(q["set"] for q in files["questions.json"]) == {
            "dev": 18, "demo": 22} else ["questions.json"],
        "every chunk_id resolves": sorted(used - files["chunks.json"].keys()),
        f"guide excerpts of at most {EXCERPT_CHARS} characters": find_long_excerpts(files),
        "nothing of the blind set": find_leaks(files, private_texts()),
        "no personal data": find_personal_data(files, names_in_tables()),
        "exported from a clean commit": [files["meta.json"]["commit"]] if "dirty" in files["meta.json"]["commit"] else [],
    }


def main() -> int:
    utf8_console()
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--check", action="store_true", help="only check web/data")
    p.add_argument("--out", type=Path, default=OUT_DIR)
    args = p.parse_args()
    expected = build(load_notes())
    if not args.check:
        write(expected, args.out)
    results = check(read(args.out), expected)
    for name, problems in results.items():
        print(f"{'FAIL' if problems else 'ok  '} {name}" + (f": {len(problems)}" if problems else ""))
        for problem in problems[:20]:
            print(f"       {problem}")
    return int(any(results.values()))


if __name__ == "__main__":
    sys.exit(main())
