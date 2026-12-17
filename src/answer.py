"""Answer a question with the local LLM, using only the retrieved chunks.

Reused from peru-university-regulations-rag (rag/answer.py). Each chunk reaches the LLM with a ready-made CITA built
here from its metadata (document + pages), never by the LLM. After generation the code rewrites citations the LLM
altered into the exact CITA and appends the disclaimer, so these parts never depend on the LLM. The previous project's
ÁMBITO, VIGENCIA and NOTA fields are not carried over: this corpus has no such metadata.
"""

from dataclasses import dataclass, field
import hashlib
import json
import re
import time
import urllib.error
import urllib.request

from src import calc as calc_mod
from src import search as search_mod
from src.config import (DENSE_SEARCH, EXTRA_CAP, LLM_MODEL, LLM_NUM_CTX, LLM_SEED, LLM_TEMPERATURE, LLM_THINK, LLM_TIMEOUT_S,
                        MAX_PER_DOC, OLLAMA_URL, PROMPT_TEMPLATE, QUERY_REWRITE, RANKING, REWRITE_ORIGINAL_WEIGHT,
                        REWRITE_PROMPT, REWRITE_VARIANTS, TOP_K)

NOT_COVERED = "Los documentos no cubren esta pregunta."
PARTIAL_MARK = "Los documentos no cubren:"
DISCLAIMER = "Información referencial basada en normas públicas; verifica el texto oficial vigente."
LABELS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"   # one per chunk: top-k + MAX_EXTRA_CHUNKS must fit


# ---------------------------------------------------------------- citations

def pages(meta: dict) -> str:
    """'p. 3' or 'pp. 17-19'."""
    a, b = meta["page_start"], meta["page_end"]
    return f"p. {a}" if a == b else f"pp. {a}-{b}"


def citation(meta: dict) -> str:
    """'(Carpeta tributaria RMT, p. 3)': the document name that heads the route, and the pages of the chunk."""
    return f"({meta['doc']}, {pages(meta)})"


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[—–-]", "-", s)).strip()


def _citation_core(meta: dict) -> str:
    """Citation without parentheses: 'Carpeta tributaria RMT, p. 3'."""
    return citation(meta)[1:-1]


def cited_chunks(answer_text: str, chunks: list[dict]) -> list[dict]:
    """Chunks whose citation appears in the answer. Tolerates citations grouped in one parenthesis "(A; B)" and
    dash/spacing variants; "p. 3" does not match "p. 31". Chunks of the same document and pages share a citation:
    all of them count as cited."""
    text = _norm(answer_text)
    return [c for c in chunks if re.search(re.escape(_norm(_citation_core(c))) + r"(?![\w-])", text)]


def _matching_chunk(part: str, chunks: list[dict]) -> dict | None:
    """The context chunk a citation written by the LLM refers to, despite an added suffix or variation.

    Matches when the written part starts with the chunk's citation core ("Carpeta tributaria RMT, p. 3, tabla 1"), or
    is a shortened core that ends at a word boundary. A shortening that names no page ("Carpeta tributaria RMT")
    matches nothing."""
    p = _norm(part)
    full = [c for c in chunks if re.match(re.escape(_norm(_citation_core(c))) + r"(?:\s*[-,].*)?$", p)]
    if full:
        return max(full, key=lambda c: len(_citation_core(c)))
    short = [c for c in chunks if re.match(re.escape(p) + r"(?![\w-])", _norm(_citation_core(c)))]
    names_page = re.search(r"\bpp?\. ?\d", p)
    return short[0] if names_page and len({_citation_core(c) for c in short}) == 1 else None


def normalize_citations(answer_text: str, chunks: list[dict]) -> str:
    """Rewrite every citation that refers to a context chunk as that chunk's exact CITA. Grouped citations
    "(A; B)" keep their grouping; parentheses that cite nothing in the context are left untouched."""
    def fix(m: re.Match) -> str:
        parts = [s.strip() for s in m.group(1).split(";")]
        hits = [_matching_chunk(s, chunks) for s in parts]
        if not any(hits):
            return m.group(0)
        return "(" + "; ".join(citation(c)[1:-1] if c else s for s, c in zip(parts, hits)) + ")"
    return re.sub(r"\(([^()]+)\)", fix, answer_text)


def finalize(raw: str, chunks: list[dict]) -> tuple[str, list[dict]]:
    """Exact citations, then the disclaimer. Returns (text, cited chunks)."""
    text = normalize_citations(raw, chunks)
    return with_disclaimer(text), cited_chunks(text, chunks)


# ---------------------------------------------------------------- context and coverage

def build_context(chunks: list[dict]) -> str:
    return "\n\n".join(f'[{label}] CITA: {citation(c)}\nTEXTO:\n"""\n{c["text"]}\n"""'
                       for label, c in zip(LABELS, chunks))


def prompt_sha256(prompt: str) -> str:
    return hashlib.sha256(prompt.encode("utf-8")).hexdigest()


def build_prompt(question: str, chunks: list[dict], template_path=PROMPT_TEMPLATE, calculo: str = "") -> str:
    """The template with its slots filled. {calculo} is empty with no calculation (src/calc.py), so the prompt is then
    byte for byte the one of a template without that slot."""
    template = template_path.read_text(encoding="utf-8")
    return (template.replace("{calculo}", calculo).replace("{contexto}", build_context(chunks))
            .replace("{pregunta}", question.strip()))


def with_calculation(question: str, chunks: list[dict]) -> tuple[list[dict], str, str, list[str]]:
    """(chunks, block, total, pinned). Phase 1, a calculation: its source chunks are added to the context when missing,
    so the block's citations resolve like any other. Phase 2a, a question on the rates with no amount: the sources of
    the rates are pinned into the context when missing, with no block. Otherwise: (chunks, "", "", [])."""
    have = {c["chunk_id"] for c in chunks}
    if calc_mod.detect(question) is None:
        if not calc_mod.asks_rates(question):
            return chunks, "", "", []
        stored = search_mod.stored_chunks()
        by_id = {c["chunk_id"]: c for c in stored}
        pinned = [cid for cid in calc_mod.pinned_ids(stored) if cid not in have]
        return chunks + [by_id[cid] for cid in pinned], "", "", pinned
    ids = calc_mod.param_ids(search_mod.stored_chunks())
    needed = list(dict.fromkeys(ids.values()))
    chunks = chunks + search_mod.by_ids([cid for cid in needed if cid not in have])
    cite = {c["chunk_id"]: citation(c) for c in chunks}
    block, _, total = calc_mod.block(question, cite, ids)
    return chunks, block, total, []


def coverage(answer_text: str) -> str:
    """none: nothing relevant (fixed phrase at the start) · partial: answers a part and says what is missing ·
    full: otherwise."""
    text = answer_text.strip()
    if text.startswith(NOT_COVERED):
        return "none"
    if re.search(r"(?m)^\W*" + re.escape(PARTIAL_MARK), text):
        return "partial"
    return "full"


def with_disclaimer(answer_text: str) -> str:
    text = answer_text.rstrip()
    if text.endswith(DISCLAIMER):
        text = text[: -len(DISCLAIMER)].rstrip()
    return f"{text}\n\n{DISCLAIMER}"


# ---------------------------------------------------------------- LLM

class LLMError(RuntimeError):
    pass


def call_llm(prompt: str, num_ctx: int = LLM_NUM_CTX) -> tuple[str, int]:
    body = json.dumps({
        "model": LLM_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "think": LLM_THINK,
        "options": {"temperature": LLM_TEMPERATURE, "seed": LLM_SEED, "num_ctx": num_ctx},
    }).encode("utf-8")
    request = urllib.request.Request(OLLAMA_URL + "/api/chat", data=body,
                                     headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=LLM_TIMEOUT_S) as r:
            data = json.loads(r.read())
    except urllib.error.URLError as e:
        raise LLMError(f"Ollama at {OLLAMA_URL} with {LLM_MODEL!r} failed: {e}. Is `ollama serve` running?") from e
    tokens = data.get("prompt_eval_count", 0)
    if tokens >= num_ctx:
        raise LLMError(f"prompt reached num_ctx ({tokens} >= {num_ctx}): context was truncated")
    return data["message"]["content"].strip(), tokens


# ---------------------------------------------------------------- query rewriting (multi-query, off by default)

def parse_variants(raw: str, question: str, n: int = REWRITE_VARIANTS) -> list[str]:
    """One variant per line; bullets and numbering the LLM may add anyway are stripped; empty lines, repeats and
    a copy of the question are dropped; at most n."""
    out = []
    for line in raw.splitlines():
        v = re.sub(r"^\s*(?:[-*•]|\d+[.)])\s*", "", line).strip()
        if v and v.lower() != question.strip().lower() and v.lower() not in (x.lower() for x in out):
            out.append(v)
    return out[:n]


def rewrite(question: str) -> list[str]:
    """Variants of the question written by the LLM. Its prompt (REWRITE_PROMPT) is written for this corpus when the
    multi-query experiment is planned; until then turning it on fails."""
    if not REWRITE_PROMPT.exists():
        raise FileNotFoundError(f"{REWRITE_PROMPT} is not written yet: the multi-query experiment needs it")
    prompt = REWRITE_PROMPT.read_text(encoding="utf-8").replace("{pregunta}", question.strip())
    raw, _ = call_llm(prompt)
    return parse_variants(raw, question)


def warmup(rerank: bool = True, num_ctx: int = LLM_NUM_CTX) -> None:
    """Load embedder, reranker, index and the LLM (with this num_ctx) outside any timer."""
    search_mod.warmup(rerank)
    call_llm("Responde solo: ok", num_ctx)


# ---------------------------------------------------------------- pipeline

@dataclass
class Answer:
    question: str
    text: str                 # exact citations + disclaimer
    raw: str                  # the LLM output as generated, before finalize() (for the eval: model vs code)
    coverage: str             # none | partial | full
    retrieved: list[dict]     # chunks given to the LLM, with "label", "citation", "cited"
    t_search: float
    t_generate: float
    prompt_tokens: int
    variants: list[str] = field(default_factory=list)   # rewritten queries (multi-query), empty when off
    t_rewrite: float = 0.0
    prompt_sha256: str = ""  # of the exact prompt sent to the LLM (UTF-8), to prove two runs gave it the same prompt
    calc: str = ""           # block of src/calc.py given to the LLM, empty with no calculation
    calc_total: str = ""     # its total, to check that the answer carries it
    pinned: list[str] = field(default_factory=list)   # chunks pinned into the context by src/calc.py (phase 2a)


def answer(question: str, rerank: bool = True, k: int = TOP_K, max_per_doc: int | None = MAX_PER_DOC,
           rewrite_query: bool = QUERY_REWRITE, template_path=PROMPT_TEMPLATE,
           extra_cap: int | None = EXTRA_CAP, ranking: str = RANKING, num_ctx: int = LLM_NUM_CTX,
           original_weight: float = REWRITE_ORIGINAL_WEIGHT, dense: str = DENSE_SEARCH) -> Answer:
    t0 = time.perf_counter()
    variants = rewrite(question) if rewrite_query else []
    t_rewrite = time.perf_counter() - t0

    t0 = time.perf_counter()
    chunks = search_mod.search(question, k=k, rerank=rerank, max_per_doc=max_per_doc, variants=variants,
                               extra_cap=extra_cap, ranking=ranking, original_weight=original_weight, dense=dense)
    t_search = time.perf_counter() - t0

    t0 = time.perf_counter()
    chunks, calculo, calc_total, pinned = with_calculation(question, chunks)
    prompt = build_prompt(question, chunks, template_path, calculo)
    raw, tokens = call_llm(prompt, num_ctx)
    t_generate = time.perf_counter() - t0

    text, cited = finalize(raw, chunks)
    cited_ids = {c["chunk_id"] for c in cited}
    for label, c in zip(LABELS, chunks):
        c.update(label=label, citation=citation(c), cited=c["chunk_id"] in cited_ids)
    return Answer(question, text, raw, coverage(raw), chunks, t_search, t_generate, tokens, variants, t_rewrite,
                  prompt_sha256(prompt), calculo, calc_total, pinned)
