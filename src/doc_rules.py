"""One card per indexable document: content pages, noise lines, end marker, headings. Measured on the documents on
2026-12-14 (docs/bitacora.md); no global rules.

Heading styles (digital pages only; OCR lines have no style, so norms use "none"):
- "larger": median font size at least STYLE_SIZE_STEP above the document's body size;
- "bold": mostly bold characters (Bold, Black, Medium... fonts);
- "styled": either of the two;
- "caps": all letters before any "(" in capitals (#7 writes its subsections in body size, not bold);
- "none": the pattern alone.
"""
import re
from dataclasses import dataclass, field

STYLE_SIZE_STEP = 0.9

_ORD = (r"(?:PRIMERA|SEGUNDA|TERCERA|CUARTA|QUINTA|SEXTA|S[ÉE]PTIMA|OCTAVA|NOVENA|D[ÉE]CIMA|UND[ÉE]CIMA|"
        r"DUOD[ÉE]CIMA|[ÚU]NICA)")
NORM_HEADINGS = (
    (1, r"CAP[ÍI]TULO\s+[IVXLC]+\b.*", "none"),
    (1, r"DISPOSICI(?:ÓN|ON|ONES)\s+COMPLEMENTARIAS?\b.*", "none"),
    (2, r"(?:Art[íi]culo|ART[ÍI]CULO)\s+\d+[°º]?\s*\.?\s*[-–—].*", "none"),
    (2, rf"(?i:{_ORD})\s*\.\s*[-–—]?\s*\S.*", "none"),     # "PRIMERA.- Pagos…" and "Primera. Vigencia…"
)


@dataclass(frozen=True)
class Heading:
    level: int        # 0 part, 1 chapter or section, 2 article or subsection
    pattern: re.Pattern
    style: str
    label: str | None = None   # route element instead of the heading's own text (long part titles)


@dataclass(frozen=True)
class DocRules:
    short: str                                   # root of every route, e.g. "D. Leg. 1269"
    kind: str                                    # "norm" (never merged) | "guide" (short sections merged) | "whole"
    pages: tuple[int, int] | None = None         # content pages, 1-based inclusive (None: all)
    noise: tuple[str, ...] = ()                  # lines to drop, full match
    page_number_last: bool = False               # the last line of a page, a bare number, is the folio
    end: str | None = None                       # the document ends right before the first line matching this
    first_part: str | None = None                # route element before the first part heading
    headings: tuple[tuple, ...] = ()             # (level, pattern, style[, label])
    skip_boxes: bool = False                     # full-width framed boxes are publisher notices
    _compiled: dict = field(default_factory=dict, compare=False, repr=False)

    def heading_patterns(self) -> list[Heading]:
        if "h" not in self._compiled:
            self._compiled["h"] = [Heading(h[0], re.compile(h[1]), h[2], *h[3:]) for h in self.headings]
        return self._compiled["h"]

    def is_noise(self, text: str) -> bool:
        if "n" not in self._compiled:
            self._compiled["n"] = [re.compile(rx) for rx in self.noise]
        return any(rx.fullmatch(text) for rx in self._compiled["n"])

    def is_end(self, text: str) -> bool:
        return bool(self.end and re.fullmatch(self.end, text))


RULES: dict[int, DocRules] = {
    1: DocRules("D. Leg. 1269", "norm",
                noise=(r"RÉGIMEN MYPE TRIBUTARIO DEL IMPUESTO A LA RENTA Decreto", r"Legislativo"),
                headings=NORM_HEADINGS),
    2: DocRules("D.S. 403-2016-EF", "norm",
                noise=(r"REGLAMENTO DEL R.GIMEN MYPE TRIBUTARIO DEL IMPUESTO A LA\b.*Decreto", r"RENTA\s+Supremo"),
                first_part="Decreto Supremo",
                headings=((0, r"REGLAMENTO DEL DECRETO LEGISLATIVO N\S{0,2}\s*1269\b.*", "none", "Reglamento"),
                          *NORM_HEADINGS)),
    4: DocRules("R.S. 386-2025/SUNAT", "norm",
                noise=(r"El Peruano / .*NORMAS LEGALES \d+", r"\d+ NORMAS LEGALES .*El Peruano"),
                end=r"\d{7}-\d",                  # El Peruano's publication code closes each norm
                headings=NORM_HEADINGS, skip_boxes=True),
    5: DocRules("R.S. 281-2022/SUNAT, Anexo 1", "whole"),
    6: DocRules("Carpeta tributaria RMT", "guide", pages=(2, 19),
                headings=((1, r"\d+\.\s+[A-ZÁÉÍÓÚÑ].*", "larger"), (2, r"\d+\.\d+\.?\s+\S.*", "styled"))),
    7: DocRules("Cartilla Renta Tercera Categoría 2025", "guide", pages=(3, 71), page_number_last=True,
                headings=((1, r"\d+\.\s*[A-ZÁÉÍÓÚÑ].*", "larger"), (2, r"\d+\.\d+\.?\s+\S.*", "caps"),
                          (3, r"\d+\.\d+\.\d+\.?\s+\S.*", "caps"),     # level = parts of the number: 2.3.2
                          (4, r"\d+\.\s+[A-ZÁÉÍÓÚÑ].*", "bold"))),     # 4: numbered items in bold, as "13. Gastos…"
    8: DocRules("Caso práctico RMT 2025", "guide", pages=(2, 19), page_number_last=True,
                headings=((1, r"(?:\d+\.\s+[A-ZÁÉÍÓÚÑ].*|ANEXO\s+N[º°o]\s*[\d.]+)", "bold"),
                          (2, r"(?:\d+|[A-Z])\)\s+[A-ZÁÉÍÓÚÑ].*", "bold"))),
}
