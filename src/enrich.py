"""Chunk enrichment (docs/exp-enrichment.md): for every chunk, the local LLM writes 3 questions and up to 8 colloquial
keywords a small-business owner would use to find it. Written once, at indexing time, and kept in a cache
(data/processed/enrichment.jsonl, not versioned) keyed by the chunk text, the prompt and the model.

The enrichment only feeds the embedding and the reranker; the LLM that answers always sees the original text.
Every figure of a question or keyword must appear in the chunk, or that item is dropped (and recorded).
"""
from collections.abc import Callable
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re

from src.config import DATA_DIR, LLM_MODEL, PROMPTS_DIR

ENRICH_PROMPT = PROMPTS_DIR / "enrich_es.txt"
ENRICHMENT_PATH = DATA_DIR / "processed" / "enrichment.jsonl"
N_QUESTIONS = 3
N_KEYWORDS = 8


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def build_prompt(chunk_text: str, template: str) -> str:
    return template.replace("{fragmento}", chunk_text)


# ---------------------------------------------------------------- parsing

def _items(block: str, sep: str | None) -> list[str]:
    """Lines (or " | "-separated parts) without bullets, numbering or quotes; empty ones and repeats dropped."""
    parts = [p for line in block.splitlines() for p in (line.split(sep) if sep else [line])]
    out = []
    for p in parts:
        v = re.sub(r"^\s*(?:[-*•]|\d+[.)])\s*", "", p).strip().strip('"«»').strip()
        if v and v.lower() not in (x.lower() for x in out):
            out.append(v)
    return out


def parse(raw: str) -> tuple[list[str], list[str]]:
    """(questions, keywords) from the "PREGUNTAS:" and "CLAVES:" lines. The questions may sit on the label's line or
    on the lines below it; on one line they may be separated by " | ". Markdown bold around the labels is ignored."""
    text = re.sub(r"\*\*", "", raw)
    m_q = re.search(r"(?im)^\s*PREGUNTAS\s*:", text)
    m_k = re.search(r"(?im)^\s*CLAVES\s*:", text)
    q_block = text[m_q.end():m_k.start() if m_k and m_k.start() > m_q.end() else len(text)] if m_q else ""
    k_block = text[m_k.end():] if m_k else ""
    questions = _items(q_block, "|" if "\n" not in q_block.strip() else None)[:N_QUESTIONS]
    keywords = _items(k_block.strip().splitlines()[0] if k_block.strip() else "", "|")[:N_KEYWORDS]
    return questions, keywords


# ---------------------------------------------------------------- control of figures

NUMBER_RX = re.compile(r"\d{1,3}(?:[ .,]\d{3})+(?:,\d+)?|\d+(?:[.,]\d+)?")


def value(number: str) -> Decimal:
    """The value of a figure as written in Peru: groups of 3 after a space or a dot are thousands, a comma or a dot
    before other digits is the decimal mark. "1 700" = "1.700" = 1700; "29,50" = "29,5" = 29.5; "1,5" ≠ 15."""
    if m := re.fullmatch(r"(\d{1,3}(?:[ .,]\d{3})+)(?:,(\d+))?", number):
        return Decimal(re.sub(r"\D", "", m.group(1)) + ("." + m.group(2) if m.group(2) else "")).normalize()
    return Decimal(number.replace(",", ".")).normalize()


def figures(text: str) -> set[Decimal]:
    return {value(n) for n in NUMBER_RX.findall(text)}


def unsupported(item: str, chunk_text: str) -> bool:
    """True if the item has a figure that the chunk does not have."""
    have = figures(chunk_text)
    return any(value(n) not in have for n in NUMBER_RX.findall(item))


def check(questions: list[str], keywords: list[str], chunk_text: str) -> tuple[list[str], list[str], list[str]]:
    """(questions, keywords, dropped): the items with a figure absent from the chunk are moved to dropped."""
    dropped = [x for x in questions + keywords if unsupported(x, chunk_text)]
    return ([q for q in questions if q not in dropped], [k for k in keywords if k not in dropped], dropped)


# ---------------------------------------------------------------- cache and generation

def load_cache(path: Path = ENRICHMENT_PATH) -> dict[str, dict]:
    if not path.exists():
        return {}
    return {(r := json.loads(line))["chunk_id"]: r for line in path.read_text(encoding="utf-8").splitlines() if line}


def fresh(record: dict | None, chunk: dict, prompt_sha: str, model: str) -> bool:
    return bool(record) and record["text_sha256"] == sha256(chunk["text"]) and record["prompt_sha256"] == prompt_sha \
        and record["model"] == model


def enrich_one(chunk: dict, template: str, call: Callable[[str], str], model: str = LLM_MODEL) -> dict:
    questions, keywords = parse(call(build_prompt(chunk["text"], template)))
    questions, keywords, dropped = check(questions, keywords, chunk["text"])
    return {"chunk_id": chunk["chunk_id"], "text_sha256": sha256(chunk["text"]), "prompt_sha256": sha256(template),
            "model": model, "questions": questions, "keywords": keywords, "dropped": dropped}


def enrich(chunks: list[dict], call: Callable[[str], str], path: Path = ENRICHMENT_PATH,
           template_path: Path = ENRICH_PROMPT, model: str = LLM_MODEL,
           on_done: Callable[[dict, bool], None] = lambda record, cached: None) -> list[dict]:
    """The enrichment of every chunk, in order: from the cache when fresh, else generated. The cache file is rewritten
    after each new record (an interrupted run keeps what it did) and holds only the current chunks."""
    template = template_path.read_text(encoding="utf-8")
    prompt_sha, cache, out = sha256(template), load_cache(path), []
    for chunk in chunks:
        cached = fresh(cache.get(chunk["chunk_id"]), chunk, prompt_sha, model)
        record = cache[chunk["chunk_id"]] if cached else enrich_one(chunk, template, call, model)
        cache[chunk["chunk_id"]] = record
        out.append(record)
        if not cached:
            _write(path, [cache[c["chunk_id"]] for c in chunks if c["chunk_id"] in cache])
        on_done(record, cached)
    _write(path, out)
    return out


def _write(path: Path, records: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records), encoding="utf-8")
    tmp.replace(path)


# ---------------------------------------------------------------- indexed text

def indexed_text(chunk: dict, record: dict) -> str:
    """The text for the embedding and the reranker: the route line, the enrichment, then the body. The enrichment goes
    on top so that the reranker, which truncates at 512 tokens, always sees it."""
    route, _, body = chunk["text"].partition("\n")
    line = f"Preguntas: {' | '.join(record['questions'])} · Claves: {' | '.join(record['keywords'])}"
    return f"{route}\n{line}\n{body}" if body else f"{route}\n{line}"
