"""Generate the synthetic scans of the corpus (#2 and #5) from data/raw/ into data/scanned/, and the validation scans
(#1, never indexed) into data/scanned/validation/.

    .venv/Scripts/python -m scripts.make_scans

Reproducible: same seed (src/config.py) and same official file (sha256-checked) give the same pixels. The printed
pixel hashes let you compare two runs. Run scripts.download first.
"""
import sys

from scripts.download import sha256_of
from src.config import SCAN_DPI, SCAN_SEED
from src.corpus import SCANNED, VALIDATION_SCANS
from src.scan import scan_pdf


def main() -> None:
    failed = 0
    print(f"seed {SCAN_SEED}, {SCAN_DPI} dpi")
    jobs = [(s, s.scanned_path) for s in SCANNED] + [(s, s.validation_scan_path) for s in VALIDATION_SCANS]
    for spec, dest in jobs:
        if not spec.raw_path.exists() or sha256_of(spec.raw_path) != spec.sha256:
            print(f"ERR #{spec.num} {spec.file}: missing or not the official file, run scripts.download")
            failed += 1
            continue
        report = scan_pdf(spec.raw_path, dest, spec.num)
        print(f"OK  #{spec.num} {dest.parent.name}/{dest.name}: {len(report)} pages")
        for p in report:
            print(f"    p{p.page}: rotation {p.rotation:+.3f} deg, pixels {p.pixels_sha256[:16]}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
