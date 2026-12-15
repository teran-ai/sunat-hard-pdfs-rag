"""Build an Excel workbook to review the table chunks by hand, next to an image of the page, and the text left on
three pages once their tables are taken out.

    .venv/Scripts/python -m scripts.review_chunks      (after scripts.chunk)

Output: data/processed/chunks/revision-chunks.xlsx (not versioned).
- "resumen": every table chunk with its route, context source and context; the verdict and note of each sheet.
- one sheet per table chunk: the chunk as it will be indexed (one line per row), the page cropped to the table and
  INTRO_PT above it (where the intro paragraph is), and rows to fill in.
- "texto_<doc>_p<page>": the text chunks of #1 p. 4, #4 p. 3 and #6 p. 3, to check that nothing of the tables is
  duplicated or broken, with the whole page beside them.
"""
import json
import sys

import pdfplumber
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from openpyxl.worksheet.datavalidation import DataValidation

from scripts.review_tables import BOX, HEAD, add_image, use_arial, write_checks
from src import config
from src.corpus import by_num

OUT = config.DATA_DIR / "processed" / "chunks" / "revision-chunks.xlsx"
INTRO_PT = 90                                   # points above the table shown in the image
TEXT_PAGES = ((1, 4), (4, 3), (6, 3))           # pages reviewed on 2026-12-14 that have tables
TABLE_CHECKS = ("Ruta correcta", "Contexto correcto", "Tabla completa", "Veredicto (✅/⚠️/❌)", "Nota")
TEXT_CHECKS = ("Sin restos de tablas", "Texto completo y en orden", "Veredicto (✅/⚠️/❌)", "Nota")
TEXT_WIDTH = 100                                # characters of column A


def image_bbox(bbox: list[float], width: float, height: float, above: float = INTRO_PT) -> tuple[float, ...]:
    """The table and the space above it, inside the page."""
    x0, top, x1, bottom = bbox
    return max(0.0, x0), max(0.0, top - above), min(width, x1), min(height, bottom)


def write_text(ws, lines: list[str], first_row: int = 1) -> int:
    """One line per row in column A. Returns the next free row."""
    ws.column_dimensions["A"].width = TEXT_WIDTH
    for i, line in enumerate(lines):
        cell = ws.cell(row=first_row + i, column=1, value=line)
        cell.alignment = Alignment(wrap_text=True, vertical="top")
    return first_row + len(lines)


def sheet_name(chunk: dict) -> str:
    return chunk["chunk_id"][-31:]


def main() -> int:
    if not config.CHUNKS_PATH.exists():
        print(f"{config.CHUNKS_PATH} missing: run scripts.chunk")
        return 1
    with open(config.CHUNKS_PATH, encoding="utf-8") as f:
        chunks = [json.loads(line) for line in f]
    wb = Workbook()
    summary = wb.active
    summary.title = "resumen"
    rows = []
    pdfs: dict[int, pdfplumber.PDF] = {}

    def page(num: int, number: int):
        if num not in pdfs:
            pdfs[num] = pdfplumber.open(by_num(num).raw_path)
        return pdfs[num].pages[number - 1]

    try:
        for num, number in TEXT_PAGES:
            doc = [c for c in chunks if c["num"] == num and c["kind"] == "text"
                   and c["page_start"] <= number <= c["page_end"]]
            name = f"texto_{num}_p{number}"
            ws = wb.create_sheet(name)
            lines = []
            for c in doc:
                lines += [f"[{c['chunk_id']} · {c['n_tokens']} tokens]", *c["text"].splitlines(), ""]
            nxt = write_text(ws, lines)
            verdicts = DataValidation(type="list", formula1='"✅,⚠️,❌"', allow_blank=True)
            ws.add_data_validation(verdicts)
            verdict_row = write_checks(ws, nxt + 1, verdicts, TEXT_CHECKS)
            p = page(num, number)
            add_image(ws, p, (0, 0, float(p.width), float(p.height)), 3, 1)
            rows.append((name, num, number, "texto sin tablas", "—", "", len(doc), verdict_row))

        for c in chunks:
            if c["kind"] != "table":
                continue
            name = sheet_name(c)
            ws = wb.create_sheet(name)
            nxt = write_text(ws, c["text"].splitlines())
            verdicts = DataValidation(type="list", formula1='"✅,⚠️,❌"', allow_blank=True)
            ws.add_data_validation(verdicts)
            verdict_row = write_checks(ws, nxt + 1, verdicts, TABLE_CHECKS)
            p = page(c["num"], c["table"]["page"])
            add_image(ws, p, image_bbox(c["table"]["bbox"], float(p.width), float(p.height)), 3, 1)
            part = f" (parte {c['part']}/{c['parts']})" if c["parts"] > 1 else ""
            rows.append((name, c["num"], c["table"]["page"], c["route"].split(" > ", 1)[-1] + part,
                         c["context_source"], c["context"] or "", c["n_tokens"], verdict_row))
    finally:
        for pdf in pdfs.values():
            pdf.close()

    head = ("Hoja", "Doc #", "Página", "Ruta", "Contexto de", "Contexto", "Tokens / chunks", "Veredicto", "Nota")
    for col, label in enumerate(head, 1):
        cell = summary.cell(row=1, column=col, value=label)
        cell.font, cell.fill, cell.border = Font(bold=True), HEAD, BOX
    for r, (name, num, number, route, source, context, n, verdict_row) in enumerate(rows, 2):
        values = (name, num, number, route, source, context, n,
                  f"=IF('{name}'!C{verdict_row}=\"\",\"\",'{name}'!C{verdict_row})",
                  f"=IF('{name}'!C{verdict_row + 1}=\"\",\"\",'{name}'!C{verdict_row + 1})")
        for col, value in enumerate(values, 1):
            cell = summary.cell(row=r, column=col, value=value)
            cell.border = BOX
            cell.alignment = Alignment(wrap_text=col in (4, 6), vertical="top")
            if col == 1:
                cell.hyperlink = f"#'{name}'!A1"
                cell.font = Font(color="0563C1", underline="single")
    for col, width in zip("ABCDEFGHI", (16, 6, 7, 45, 10, 60, 9, 10, 40)):
        summary.column_dimensions[col].width = width
    summary.freeze_panes = "A2"
    summary.auto_filter.ref = f"A1:I{len(rows) + 1}"
    legend = [
        ("Cómo llenarlo", True),
        ("En cada hoja, llena las celdas amarillas de \"Revisión\" (debajo del chunk). La imagen es la página del PDF"
         f" oficial recortada a la tabla y a {INTRO_PT} pt por encima, donde suele estar el párrafo de introducción.",
         False),
        ("Contexto de: in_table (fila-título de la tabla), above (párrafo de arriba), above_far (párrafo de arriba más lejos, misma sección), none (sin contexto). Filtra"
         " la columna para empezar por none.", False),
        ("Veredicto: ✅ correcto, ⚠️ errores menores, ❌ no sirve. Las columnas Veredicto y Nota se llenan solas.", False),
        ("Ejemplo — Veredicto: ⚠️ · Nota: \"contexto es el párrafo de la tabla anterior, no el de esta\".", False),
    ]
    for i, (line, bold) in enumerate(legend):
        summary.cell(row=len(rows) + 3 + i, column=1, value=line).font = Font(bold=bold)
    use_arial(wb)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    wb.save(OUT)
    print(f"{len(rows)} sheets ({sum(r[4] != '—' for r in rows)} table chunks) -> {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
