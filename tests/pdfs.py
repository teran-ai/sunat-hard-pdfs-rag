"""Minimal hand-written PDFs for tests: text at positions, and stroked rectangles (table rulings, boxes)."""


def esc(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def make_pdf(path, texts=(), rects=(), width=612, height=792, size=10, bold=()):
    """texts: (x, top, text) or (x, top, text, size), with top measured from the top of the page like pdfplumber (a
    smaller text at the same top sits raised, like a superscript); rects: (x0, top, x1, bottom).
    bold: indexes of texts set in Helvetica-Bold."""
    ops = []
    for x0, top, x1, bottom in rects:
        ops.append(f"{x0} {height - bottom} {x1 - x0} {bottom - top} re S")
    for i, (x, top, text, *own) in enumerate(texts):
        font, pt = "/F2" if i in bold else "/F1", own[0] if own else size
        ops.append(f"BT {font} {pt} Tf {x} {height - top - pt} Td ({esc(text)}) Tj ET")
    stream = "\n".join(ops)
    objs = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {width} {height}] "
        "/Resources << /Font << /F1 4 0 R /F2 6 0 R >> >> /Contents 5 0 R >>",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
        f"<< /Length {len(stream.encode('latin-1'))} >>\nstream\n{stream}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>",
    ]
    out, offsets = "%PDF-1.4\n", []
    for i, body in enumerate(objs, 1):
        offsets.append(len(out.encode("latin-1")))
        out += f"{i} 0 obj\n{body}\nendobj\n"
    xref = len(out.encode("latin-1"))
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n" + "".join(f"{o:010d} 00000 n \n" for o in offsets)
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n"
    path.write_bytes(out.encode("latin-1"))
    return path


def make_pages(path, pages, width=612, height=792):
    """A PDF of several pages. pages: one list per page of (x, top, text, size) in Helvetica, top measured from the
    top of the page; a smaller text at the same top sits raised, like a superscript."""
    fonts = "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"
    objs = ["<< /Type /Catalog /Pages 2 0 R >>", "", fonts]
    kids = []
    for texts in pages:
        stream = "\n".join(f"BT /F1 {size} Tf {x} {height - top - size} Td ({esc(text)}) Tj ET"
                           for x, top, text, size in texts)
        objs.append(f"<< /Length {len(stream.encode('latin-1'))} >>\nstream\n{stream}\nendstream")
        objs.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {width} {height}] "
                    f"/Resources << /Font << /F1 3 0 R >> >> /Contents {len(objs)} 0 R >>")
        kids.append(f"{len(objs)} 0 R")
    objs[1] = f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(kids)} >>"
    out, offsets = "%PDF-1.4\n", []
    for i, body in enumerate(objs, 1):
        offsets.append(len(out.encode("latin-1")))
        out += f"{i} 0 obj\n{body}\nendobj\n"
    xref = len(out.encode("latin-1"))
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n" + "".join(f"{o:010d} 00000 n \n" for o in offsets)
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n"
    path.write_bytes(out.encode("latin-1"))
    return path


def grid(x0, top, col_widths, row_height, n_rows):
    """The cell rectangles of a ruled table."""
    rects, y = [], top
    for _ in range(n_rows):
        x = x0
        for w in col_widths:
            rects.append((x, y, x + w, y + row_height))
            x += w
        y += row_height
    return rects
