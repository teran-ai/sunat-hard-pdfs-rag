"""Write the one image of a synthetic scan that the public site shows: the schedule table of #5 (R.S. 281-2022/SUNAT,
Anexo I) as data/scanned/ has it, cropped to the table, for the home page.

    .venv/Scripts/python -m scripts.export_web_scan

Approved by Carlos on 18/12/2026 as an exception to "nothing derived from data/ is versioned": a public norm, no personal
data, and the site says it is a test scan made from the official PDF. Run scripts.make_scans first.
"""
import sys
from pathlib import Path

from src.corpus import by_num

OUT = Path("web/src/features/overview/assets/scan-cronograma.webp")
SCALE = 2  # render at 144 dpi, then crop
CROP = (88, 158, 1542, 938)  # the table, in pixels at SCALE: left, top, right, bottom
WIDTH = 1100  # served width; the hero shows it at most ~560 px wide, so it stays sharp on 2x screens
QUALITY = 72


def main() -> None:
    import pypdfium2 as pdfium

    src = by_num(5).scanned_path
    if not src.exists():
        print(f"ERR {src}: missing, run scripts.make_scans")
        sys.exit(1)
    page = pdfium.PdfDocument(src)[0]
    image = page.render(scale=SCALE).to_pil().convert("L").crop(CROP)
    image = image.resize((WIDTH, round(image.height * WIDTH / image.width)))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    image.save(OUT, "WEBP", quality=QUALITY, method=6)
    print(f"OK  {OUT}: {image.width}x{image.height}, {OUT.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
