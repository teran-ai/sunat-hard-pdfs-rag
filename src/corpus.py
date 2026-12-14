"""Versioned manifest of the corpus: one DocSpec per document of docs/corpus.md.

This file is the single source of truth for links, file names and sha256. docs/corpus.md is the human-readable view;
tests/test_corpus.py checks that every url here also appears there.

Roles (docs/corpus.md, "Decisiones"):
- indexable: goes to the index. If scanned=True, what is indexed is the synthetic scan in data/scanned/, and the
  official file in data/raw/ is kept only as ground truth to measure OCR.
- fixture: loader test only (#3, column layout), never indexed.

layout="columns" turns on column-cropped extraction (src/columns.py) for that document only. It is set by hand per
document, never detected (decision of 2026-12-14, docs/exp-columns.md).
Validation scans (VALIDATION_SCANS): made with the same recipe and seed to test OCR rules on a document they were not
tuned on; never indexed.
"""
from dataclasses import dataclass
from pathlib import Path

from src.config import RAW_DIR, SCANNED_DIR


@dataclass(frozen=True)
class DocSpec:
    num: int            # the "#" of docs/corpus.md
    doc_id: str         # short slug
    title: str
    role: str           # "indexable" | "fixture"
    url: str            # official link, as in docs/corpus.md
    file: str           # name in data/raw/ (and in data/scanned/ if scanned)
    pages: int
    sha256: str         # of the official file, fixed on 2026-12-14
    scanned: bool = False
    layout: str = "single"   # "single" | "columns"

    @property
    def raw_path(self) -> Path:
        return RAW_DIR / self.file

    @property
    def scanned_path(self) -> Path:
        return SCANNED_DIR / self.file

    @property
    def validation_scan_path(self) -> Path:
        return SCANNED_DIR / "validation" / self.file

    @property
    def indexed_path(self) -> Path | None:
        """The file that goes to the index, or None if the document is not indexed."""
        if self.role != "indexable":
            return None
        return self.scanned_path if self.scanned else self.raw_path


DOCS: tuple[DocSpec, ...] = (
    DocSpec(1, "dl1269", "D. Leg. 1269, crea el RMT (versión SUNAT)", "indexable",
            "https://ww3.sunat.gob.pe/legislacion/mypeIR/dl1269.pdf",
            "rmt-dl1269-sunat.pdf", 11,
            "620c3fe0363a8d63fd8a9932cc284ca840cdf2f8616628e660fa4a7492fec44b"),
    DocSpec(2, "ds403", "D.S. 403-2016-EF, Reglamento del RMT", "indexable",
            "https://www.sunat.gob.pe/legislacion/mypeIR/r-dl1269.pdf",
            "rmt-ds403-2016-ef-reglamento.pdf", 9,
            "24443ab778322289d8a213b0608023ddabbc108035ede79acb1ce9f6d48b4d3a", scanned=True),
    DocSpec(3, "dl1269-ep", "D. Leg. 1269, edición de El Peruano (copia del Congreso)", "fixture",
            "https://www.leyes.congreso.gob.pe/Documentos/DecretosLegislativos/01269.pdf",
            "rmt-dl1269-el-peruano.pdf", 4,
            "e747e113aa855c452ed155156c10df8bb74f86d8bbe3e260bbdefaaa185f7542", layout="columns"),
    DocSpec(4, "rs386", "R.S. 386-2025/SUNAT, cronograma Renta Anual 2025", "indexable",
            "https://renta.sunat.gob.pe/sites/default/files/inline-files/RS%20386-2025-SUNAT.pdf",
            "rs386-2025-cronograma-renta-anual-2025.pdf", 3,
            "5de1e4833f0b8559660c5731f928f934ffd62b782f1b2d71541295da66028460", layout="columns"),
    DocSpec(5, "rs281-a1", "R.S. 281-2022/SUNAT, Anexo I: cronograma mensual", "indexable",
            "https://www.sunat.gob.pe/legislacion/superin/2022/anexo1-281-2022.pdf",
            "rs281-2022-anexo1-cronograma-mensual.pdf", 1,
            "ea18ede988ed5c03c56d5ca36252f6a59ad0668d804044f55d5c125d3a91bbe6", scanned=True),
    DocSpec(6, "carpeta-rmt", "Carpeta tributaria para nuevos inscritos – RMT", "indexable",
            "https://cdn.www.gob.pe/uploads/document/file/1733675/363257-remype-tributario.pdf?v=1750795446",
            "carpeta-tributaria-rmt.pdf", 20,
            "a619ebeb3574955ba4c3995a87b4a777da795921d1022192342baf511f697b64"),
    DocSpec(7, "cartilla-2025", "Cartilla de instrucciones Rentas de 3.ª categoría 2025", "indexable",
            "https://renta.sunat.gob.pe/sites/default/files/inline-files/cartilla%20Instrucciones%20Empresa%202025.pdf",
            "cartilla-tercera-categoria-2025.pdf", 72,
            "ab60b345963a2f1e08bb7c40755380463bfa74c26bc0899d237cf3d86bdd562c"),
    DocSpec(8, "caso-rmt", "Caso práctico RMT (Renta Anual)", "indexable",
            "https://renta.sunat.gob.pe/sites/default/files/inline-files/Caso%20practico%20RMT1.pdf",
            "caso-practico-rmt.pdf", 20,
            "31e6aa43def793b81e6b4c0d691b341da31d1a1a0f77058cedae0ab53bb96154"),
)

SCANNED: tuple[DocSpec, ...] = tuple(d for d in DOCS if d.scanned)


LAYOUTS = ("single", "columns")


def by_num(num: int) -> DocSpec:
    return next(d for d in DOCS if d.num == num)


VALIDATION_SCANS: tuple[DocSpec, ...] = (by_num(1),)   # has a real "artículo 119." without the degree sign
