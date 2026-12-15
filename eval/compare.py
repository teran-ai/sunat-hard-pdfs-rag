"""Automatic checks of one answer against its row of eval/dev-set.xlsx (rules in eval/README.md).

Reused from peru-university-regulations-rag (eval/compare.py). Pure functions, no models. They measure; they never
decide the verdict (that is done by hand in the xlsx). New here: expected sources are written as "Carpeta RMT p. 3",
"DL 1269 art. 5" or "RS 281-2022 Anexo I" and resolved to chunks by document plus page range or article (find).
"""

from dataclasses import dataclass, field
import re
import unicodedata

from src.answer import DISCLAIMER

# expected coverage by row type: the rest must be answered in full
EXPECTED_COVERAGE = {"out_of_scope": "none", "partial": "partial"}

# the short names used in expected_sources → doc_id
DOC_ALIASES = {
    "DL 1269": "dl1269",
    "DS 403-2016-EF": "ds403",
    "RS 386-2025": "rs386",
    "RS 281-2022 Anexo I": "rs281-a1",
    "Carpeta RMT": "carpeta-rmt",
    "Cartilla 2025": "cartilla-2025",
    "Caso RMT": "caso-rmt",
}


# ---------------------------------------------------------------- expected sources → chunks

def split_refs(values: list[str]) -> list[str]:
    return [r.strip() for v in values for r in v.split(";") if r.strip()]


def alternatives(ref: str) -> list[str]:
    """An expected source may accept several references, separated by " / ": "DL 1269 art. 1 / Carpeta RMT p. 3"."""
    return [a.strip() for a in ref.split(" / ") if a.strip()]


def find(ref: str, chunks: list[dict]) -> list[dict]:
    """The chunks of one reference: "<doc>" (the whole document), "<doc> p. 3" or "<doc> p. 15-16" (chunks whose pages
    overlap that range), "<doc> art. 5" (chunks whose route has "Artículo 5"). An unknown document or form finds
    nothing."""
    doc = next((a for a in sorted(DOC_ALIASES, key=len, reverse=True) if ref == a or ref.startswith(a + " ")), None)
    if doc is None:
        return []
    rest, of_doc = ref[len(doc):].strip(), [c for c in chunks if c["doc_id"] == DOC_ALIASES[doc]]
    if not rest:
        return of_doc
    if m := re.fullmatch(r"p\. (\d+)(?:-(\d+))?", rest):
        a, b = int(m.group(1)), int(m.group(2) or m.group(1))
        return [c for c in of_doc if c["page_start"] <= b and c["page_end"] >= a]
    if m := re.fullmatch(r"art\. (\d+)", rest):
        rx = re.compile(r"(?:^| > )Artículo " + m.group(1) + r"(?!\d)")
        return [c for c in of_doc if rx.search(c["route"])]
    return []


# ---------------------------------------------------------------- text matching

def normalize(text: str) -> str:
    """Lowercase, no accents, spaces collapsed."""
    s = unicodedata.normalize("NFKD", text)
    s = "".join(ch for ch in s if not unicodedata.combining(ch)).lower()
    return re.sub(r"\s+", " ", s).strip()


def without_disclaimer(text: str) -> str:
    return text.replace(DISCLAIMER, "")


def variants(text: str) -> list[str]:
    """The two readings of legal numerals in parentheses: "dos (2) semestres" → "dos semestres" and
    "dos 2 semestres". A term found in either counts."""
    t = normalize(text)
    return [re.sub(r"\s*\((\d+)\)", "", t), re.sub(r"\((\d+)\)", r"\1", t)]


def term_found(term: str, text: str) -> bool:
    """The term must start at a word start; it may end inside a word ("cerrad" finds "cerrada").
    Alternatives separated by " / " ("2 años / dos años"): any of them counts."""
    vs = variants(text)
    for alt in (a.strip() for a in term.split(" / ")):
        rx = re.compile(r"(?<![a-z0-9])" + re.escape(normalize(alt)))
        if alt and any(rx.search(v) for v in vs):
            return True
    return False


def split_terms(value: str) -> list[str]:
    return [t.strip() for t in value.split("|") if t.strip()]


# ---------------------------------------------------------------- one answer

@dataclass
class Checks:
    must_say_missing_full: list[str] = field(default_factory=list)
    must_say_missing_raw: list[str] = field(default_factory=list)
    must_not_say_found_full: list[str] = field(default_factory=list)
    must_not_say_found_raw: list[str] = field(default_factory=list)
    sources_expected: list[str] = field(default_factory=list)
    sources_not_retrieved: list[str] = field(default_factory=list)
    sources_not_cited: list[str] = field(default_factory=list)
    coverage: str = ""
    coverage_expected: str = ""
    n_cited: int = 0

    @property
    def retrieval_recall(self) -> float | None:
        n = len(self.sources_expected)
        return None if not n else (n - len(self.sources_not_retrieved)) / n

    @property
    def citation_recall(self) -> float | None:
        n = len(self.sources_expected)
        return None if not n else (n - len(self.sources_not_cited)) / n

    @property
    def coverage_ok(self) -> bool:
        ok = self.coverage == self.coverage_expected
        if self.coverage_expected == "none":
            ok = ok and self.n_cited == 0
        return ok

    def failed(self) -> list[str]:
        """Names of the checks that did not pass (a measurement, not a verdict)."""
        out = []
        if self.must_say_missing_full:
            out.append("must_say(full)")
        if self.must_say_missing_raw:
            out.append("must_say(raw)")
        if self.must_not_say_found_full:
            out.append("must_not_say(full)")
        if self.must_not_say_found_raw:
            out.append("must_not_say(raw)")
        if self.sources_not_retrieved:
            out.append("retrieval")
        if self.sources_not_cited:
            out.append("citation")
        if not self.coverage_ok:
            out.append("coverage")
        return out


def check(row: dict, full_text: str, raw_text: str, retrieved: list[dict], cited: list[dict],
          coverage: str, chunks: list[dict]) -> Checks:
    """row: a row of eval/dev-set.xlsx · full_text: what the user sees · raw_text: the LLM output alone ·
    retrieved/cited: chunks given to the LLM / cited in the answer · chunks: the whole corpus (to resolve refs)."""
    full, raw = without_disclaimer(full_text), without_disclaimer(raw_text)
    say, not_say = split_terms(row["must_say"]), split_terms(row["must_not_say"])
    refs = split_refs([row["expected_sources"]])
    got = {c["chunk_id"] for c in retrieved}
    cit = {c["chunk_id"] for c in cited}
    unresolved = [a for r in refs for a in alternatives(r) if not find(a, chunks)]
    if unresolved:
        raise ValueError(f"row {row['id']}: expected sources not found in the corpus: {unresolved}")
    # an expected source with alternatives counts once, and any of them satisfies it
    ids = {r: {c["chunk_id"] for a in alternatives(r) for c in find(a, chunks)} for r in refs}
    return Checks(
        must_say_missing_full=[t for t in say if not term_found(t, full)],
        must_say_missing_raw=[t for t in say if not term_found(t, raw)],
        must_not_say_found_full=[t for t in not_say if term_found(t, full)],
        must_not_say_found_raw=[t for t in not_say if term_found(t, raw)],
        sources_expected=refs,
        sources_not_retrieved=[r for r in refs if not ids[r] & got],
        sources_not_cited=[r for r in refs if not ids[r] & cit],
        coverage=coverage,
        coverage_expected=EXPECTED_COVERAGE.get(row["type"], "full"),
        n_cited=len(cit),
    )
