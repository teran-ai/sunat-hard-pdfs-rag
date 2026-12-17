"""References to the corpus as people write them: "Carpeta RMT p. 3", "DL 1269 art. 5", "RS 281-2022 Anexo I".

Resolved to chunks by document plus page range or article. Used by the eval's expected sources (eval/compare.py) and
by the sources pinned by src/calc.py; it lives in src/ so that src/ does not depend on eval/.
"""
import re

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
