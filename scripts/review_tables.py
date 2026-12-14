"""Build an Excel workbook to review by hand the tables pdfplumber extracts, next to an image of each page.

    .venv/Scripts/python -m scripts.review_tables

Output: data/processed/tables/revision-tablas.xlsx (not versioned). One sheet per table: the cells pdfplumber extracts
(default settings, the same as scripts.dump_tables) on the left, the page rendered at 110 dpi and cropped to the
table on the right, and rows to fill in below. A "resumen" sheet links each sheet's verdict. Needs openpyxl.
One more sheet holds the schedule of #4 p. 3 (art. 5) as the column-cropped extraction reads it (layout="columns").
"""
import io
import math
import re
import string
import sys

import pdfplumber
from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from scripts.dump_tables import PAGES, TABLES_DIR
from src.columns import extract_by_columns
from src.corpus import by_num

OUT = TABLES_DIR / "revision-tablas.xlsx"
DPI = 110
MARGIN = 12                 # points around the table bbox in the image
MAX_COL_WIDTH = 40          # characters
CHECKS = ("Filas/columnas completas", "Valores en su celda", "Números completos", "Encabezados presentes",
          "Veredicto (✅/⚠️/❌)", "Nota")
THIN = Side(style="thin", color="808080")
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
HEAD = PatternFill("solid", fgColor="DDEBF7")
TODO = PatternFill("solid", fgColor="FFF2CC")
FONT = "Arial"
SCHEDULE = (4, 3, 0)        # (document #, page, index of the table on the page): art. 5 schedule of #4


def text(cell: str | None) -> str:
    return "" if cell is None else cell


def write_table(ws, table: list[list[str | None]]) -> tuple[int, int]:
    """Write the cells from B2 (row and column numbers in row 1 and column A) and size them. Returns (rows, cols)."""
    n_rows, n_cols = len(table), max((len(r) for r in table), default=0)
    widths = [6] * n_cols
    for c in range(n_cols):
        h = ws.cell(row=1, column=c + 2, value=f"c{c + 1}")
        h.font, h.fill, h.border, h.alignment = Font(bold=True), HEAD, BOX, Alignment(horizontal="center")
    for r, row in enumerate(table):
        idx = ws.cell(row=r + 2, column=1, value=f"f{r + 1}")
        idx.font, idx.fill, idx.border = Font(bold=True), HEAD, BOX
        for c in range(n_cols):
            value = text(row[c]) if c < len(row) else ""
            cell = ws.cell(row=r + 2, column=c + 2, value=value)
            cell.border, cell.alignment = BOX, Alignment(wrap_text=True, vertical="top")
            if c >= len(row) or row[c] is None:
                cell.fill = PatternFill("solid", fgColor="F2F2F2")   # None from pdfplumber (merged/missing cell)
            longest = max((len(line) for line in value.split("\n")), default=0)
            widths[c] = min(MAX_COL_WIDTH, max(widths[c], longest + 2))
    ws.column_dimensions["A"].width = 6
    for c, w in enumerate(widths):
        ws.column_dimensions[get_column_letter(c + 2)].width = w
    for r, row in enumerate(table):    # Excel does not autofit rows written by openpyxl: estimate wrapped lines
        lines = 1
        for c in range(len(row)):
            lines = max(lines, sum(max(1, math.ceil(len(l) / max(1, widths[c] - 1))) for l in text(row[c]).split("\n")))
        ws.row_dimensions[r + 2].height = min(409, 15 * lines)
    return n_rows, n_cols


def write_checks(ws, first_row: int, verdicts: DataValidation, checks: tuple[str, ...] = CHECKS) -> int:
    """Rows to fill in by hand below the table. Returns the row of the verdict."""
    title = ws.cell(row=first_row, column=1, value="Revisión")
    title.font = Font(bold=True)
    verdict_row = 0
    for i, label in enumerate(checks, 1):
        r = first_row + i
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=2)
        lab = ws.cell(row=r, column=1, value=label)
        lab.font, lab.fill, lab.border = Font(bold=True), HEAD, BOX
        ws.cell(row=r, column=2).border = BOX
        ws.merge_cells(start_row=r, start_column=3, end_row=r, end_column=6)
        val = ws.cell(row=r, column=3)
        val.fill, val.border, val.alignment = TODO, BOX, Alignment(wrap_text=True, vertical="top")
        for c in range(4, 7):
            ws.cell(row=r, column=c).border = BOX
        if label.startswith("Veredicto"):
            verdict_row = r
            verdicts.add(val)
        if label == "Nota":
            ws.row_dimensions[r].height = 60
    return verdict_row


def add_image(ws, page, bbox, anchor_col: int, anchor_row: int = 2) -> None:
    x0, top, x1, bottom = bbox
    box = (max(0, x0 - MARGIN), max(0, top - MARGIN), min(page.width, x1 + MARGIN), min(page.height, bottom + MARGIN))
    buf = io.BytesIO()
    page.crop(box).to_image(resolution=DPI).original.save(buf, format="PNG")
    buf.seek(0)
    ws.add_image(XLImage(buf), f"{get_column_letter(anchor_col)}{anchor_row}")


def schedule_rows(text: str) -> list[tuple[str, str]]:
    """(dígito, fecha) per line of the art. 5 schedule in the column-cropped text; other lines as ("", line)."""
    start = text.find("siguiente cronograma:")
    end = text.find("Artículo 6", start)
    if start < 0 or end < 0:
        return []
    rows = []
    for line in text[start:end].splitlines()[1:]:
        m = re.fullmatch(r"(\d)\s+(\d{1,2} de \w+ de \d{4})", line.strip())
        rows.append((m.group(1), m.group(2)) if m else ("", line.strip()))
    return [r for r in rows if any(r)]


def add_schedule_sheet(wb) -> tuple:
    """Sheet with the column-cropped reading of the #4 p. 3 schedule, its image and rows for the verdict."""
    num, page_no, index = SCHEDULE
    spec = by_num(num)
    name = f"{num}_p{page_no}_columnas"
    ws = wb.create_sheet(name)
    with pdfplumber.open(spec.raw_path) as pdf:
        page = pdf.pages[page_no - 1]
        table = [["Dígito RUC", "Fecha de vencimiento (o línea tal cual)"],
                 *[list(r) for r in schedule_rows(extract_by_columns(page))]]
        verdicts = DataValidation(type="list", formula1='"✅,⚠️,❌"', allow_blank=True)
        ws.add_data_validation(verdicts)
        n_rows, n_cols = write_table(ws, table)
        verdict_row = write_checks(ws, n_rows + 3, verdicts)
        add_image(ws, page, page.find_tables()[index].bbox, max(n_cols, 5) + 3)
    ws.freeze_panes = "B2"
    print(f"{name}: {n_rows}x{n_cols} (column-cropped text, not pdfplumber's table)")
    return name, num, spec.doc_id, page_no, f"{n_rows}x{n_cols}", "— (extracción por columnas)", verdict_row


def add_legend(ws, first_row: int) -> None:
    """How to fill in the workbook, with one example of the expected format."""
    lines = [
        ("Cómo llenarlo", True),
        ("En cada hoja, llena las celdas amarillas de \"Revisión\" (debajo de la tabla). La imagen de la derecha es la"
         " página del PDF oficial recortada a la tabla.", False),
        ("Veredicto: elige ✅ (correcta), ⚠️ (errores menores) o ❌ (no sirve) en la lista. Las columnas Veredicto y"
         " Nota de esta hoja se llenan solas.", False),
        ("Celdas grises de las tablas: pdfplumber devolvió None (celda combinada o vacía).", False),
        ("Ejemplo — Veredicto: ⚠️ · Nota: \"f3 partida en dos celdas; montos completos\".", False),
    ]
    for i, (line, bold) in enumerate(lines):
        cell = ws.cell(row=first_row + i, column=1, value=line)
        cell.font = Font(bold=bold)


def use_arial(wb) -> None:
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for cell in row:
                f = cell.font
                cell.font = Font(name=FONT, size=f.size or 10, bold=f.bold, italic=f.italic, color=f.color,
                                 underline=f.underline)


def main() -> None:
    wb = Workbook()
    summary = wb.active
    summary.title = "resumen"
    rows = []
    for num, page_no in PAGES:
        spec = by_num(num)
        if not spec.raw_path.exists():
            print(f"ERR #{num}: {spec.file} missing, run scripts.download")
            sys.exit(1)
        with pdfplumber.open(spec.raw_path) as pdf:
            page = pdf.pages[page_no - 1]
            found = page.find_tables()
            for n, ft in enumerate(found):
                table = ft.extract()
                suffix = f"_{string.ascii_lowercase[n]}" if len(found) > 1 else ""
                name = f"{num}_p{page_no}{suffix}"
                ws = wb.create_sheet(name)
                verdicts = DataValidation(type="list", formula1='"✅,⚠️,❌"', allow_blank=True)
                ws.add_data_validation(verdicts)
                n_rows, n_cols = write_table(ws, table)
                verdict_row = write_checks(ws, n_rows + 3, verdicts)
                add_image(ws, page, ft.bbox, max(n_cols, 5) + 3)
                ws.freeze_panes = "B2"
                csv_name = f"{spec.doc_id}-p{page_no:03d}-t{n + 1}.csv"
                rows.append((name, num, spec.doc_id, page_no, f"{n_rows}x{n_cols}", csv_name, verdict_row))
                print(f"{name}: {n_rows}x{n_cols} ({csv_name})")
        if not found:
            print(f"#{num} p{page_no}: no tables")
    rows.append(add_schedule_sheet(wb))

    head = ("Hoja", "Doc #", "doc_id", "Página", "Filas x cols", "CSV", "Veredicto", "Nota")
    for c, label in enumerate(head, 1):
        cell = summary.cell(row=1, column=c, value=label)
        cell.font, cell.fill, cell.border = Font(bold=True), HEAD, BOX
    for r, (name, num, doc_id, page_no, shape, csv_name, verdict_row) in enumerate(rows, 2):
        values = (name, num, doc_id, page_no, shape, csv_name,
                  f"=IF('{name}'!C{verdict_row}=\"\",\"\",'{name}'!C{verdict_row})",
                  f"=IF('{name}'!C{verdict_row + 1}=\"\",\"\",'{name}'!C{verdict_row + 1})")
        for c, value in enumerate(values, 1):
            cell = summary.cell(row=r, column=c, value=value)
            cell.border = BOX
            if c == 1:
                cell.hyperlink = f"#'{name}'!A1"
                cell.font = Font(color="0563C1", underline="single")
    for col, width in zip("ABCDEFGH", (10, 7, 18, 8, 12, 30, 11, 50)):
        summary.column_dimensions[col].width = width
    summary.freeze_panes = "A2"
    add_legend(summary, len(rows) + 3)
    use_arial(wb)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    wb.save(OUT)
    print(f"-> {OUT}")


if __name__ == "__main__":
    main()
