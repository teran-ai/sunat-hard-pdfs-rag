"""Chunks of the indexable corpus: text by citable unit, and every data table as its own markdown chunk.

Base of the previous project (docs/base-proyectos-rag.md, phases 2 and 7), with these changes:
- every data table is its own chunk (src/tables.py) and is taken out of the text (src/page_text.py);
- the input is this repo's extraction: the per-document layout flag, and OCR (with the degree fix) on the pages that
  need it, where headings are found by pattern only and paragraphs by blank lines;
- metadata adds pages, the source layer and whether the document is a scan.

Units: an article (or a disposition) in the norms, a numbered section in the guides, the whole page for #5. Each chunk
starts with its route. Above CHUNK_MAX_TOKENS a unit is split between paragraphs (then sentences) with
CHUNK_OVERLAP_TOKENS of overlap; guide sections below CHUNK_MIN_TOKENS are merged with the next one; articles never.
"""
import collections
import re
from dataclasses import dataclass, field, replace
from pathlib import Path

import pdfplumber

from src import config
from src.corpus import DOCS, DocSpec
from src.doc_rules import RULES, STYLE_SIZE_STEP, DocRules
from src.extract import PageExtraction, ocr_pages
from src.lines import Line, join_wrapped, starts_paragraph
from src.page_text import footnote_lines, ocr_lines, page_lines, page_regions, table_region
from src.pii import mask, mask_table
from src.tables import Table, data_tables, far_paragraph, paragraph_context, table_chunks, table_context
from src.tokens import count_tokens

INTRO = "Introducción"      # route element of the text before the first heading
# A Spanish title never ends on one of these: a heading line ending so continues on the next line.
OPEN_WORDS = frozenset("a al ante con de del e el en entre la las lo los o para por que se sin sobre su sus u un una "
                       "y".split())
MAX_HEADING_LINES = 5
MAX_GUIDE_WRAP_LINES = 2    # lines a guide title takes in another style (see _wraps_guide_title)
LIST_ITEM = re.compile(r"[a-z]{1,2}[.)]\s")
TITLE_END = ".:;!?"
# "(", ")" and a subsection reference "c)" / "ii)" with no "(" of its own (see open_parens)
PAREN_TOKEN = re.compile(r"\(|(?<![(\w])(?:[a-z]{1,2}|[ivx]+)\)|\)")
SMALLER_REF_PT = 1.05       # a guide title's legal reference, still in its parenthesis, may be 1 pt smaller


@dataclass
class TableItem:
    table: Table
    context: str | None
    context_source: str
    rows: list[list[str | None]]
    route: list[str] = field(default_factory=list)     # route of the unit where the table was found
    far: list[Line] = field(default_factory=list)      # with no context: the paragraph above beyond the gap limit


@dataclass
class Unit:
    route: list[str]
    level: int
    heading: str | None = None
    paragraphs: list[list[Line]] = field(default_factory=list)
    tables: list[TableItem] = field(default_factory=list)
    _break: bool = True

    def add(self, line: Line) -> None:
        prev = self.paragraphs[-1][-1] if self.paragraphs else None
        if self._break or starts_paragraph(prev, line):
            self.paragraphs.append([line])
        else:
            self.paragraphs[-1].append(line)
        self._break = False

    def lines(self) -> list[Line]:
        return [ln for p in self.paragraphs for ln in p]


# ---------- reading the document ----------

def needs_ocr(page: pdfplumber.page.Page, scanned: bool) -> bool:
    """OCR only for scans and pages without a text layer (decision of 2026-12-14). Unlike the extraction report,
    a page mostly made of images keeps its text layer, which is exact: the text of its screenshots (captures of
    SUNAT's website, #6 pp. 7, 9 and 10) is noise and is not indexed."""
    return scanned or len((page.extract_text() or "").strip()) < config.OCR_MIN_CHARS


def _with_footnotes(page_items: list[Line | TableItem], body: float | None) -> list[Line | TableItem]:
    """The page with its footnote lines marked (digital pages only: OCR lines have no size)."""
    lines = [it for it in page_items if isinstance(it, Line)]
    if not lines or lines[0].source != "pdfplumber":
        return page_items
    marked = iter(footnote_lines(lines, body))
    return [next(marked) if isinstance(it, Line) else it for it in page_items]


def note_block(notes: list[Line]) -> list[Line]:
    """Footnotes as paragraphs of their own: a blank line before each note and after the last one."""
    out: list[Line] = []
    for ln in notes:
        if ln.text.startswith("[^"):
            out.append(replace(ln, text=""))
        out.append(ln)
    return out + [replace(notes[-1], text="")] if notes else []


def notes_position(items: list[Line | TableItem], page: list[Line | TableItem]) -> int:
    """Where the footnotes of the previous page go in this one: at its start, unless the last paragraph of the previous
    page goes on here (no final punctuation); then right after that paragraph ends."""
    prev = next((it for it in reversed(items) if isinstance(it, Line) and it.text and not it.note), None)
    if prev is None or re.sub(r"\[\^[\d.]+\]", "", prev.text).rstrip()[-1:] in TITLE_END:
        return 0
    for k, it in enumerate(page):
        if not isinstance(it, Line) or not it.text or starts_paragraph(prev, it):
            return k
        prev = it
    return len(page)


def read_items(spec: DocSpec, rules: DocRules, path: Path | None = None) -> list[Line | TableItem]:
    """Lines and tables of the content pages in reading order, noise removed, cut at the end marker."""
    path = path or spec.indexed_path
    scanned = path == spec.scanned_path and spec.scanned
    items: list[Line | TableItem] = []
    notes: list[Line] = []                  # footnotes of the previous page, waiting for its last paragraph to end
    pages: list[list[Line | TableItem]] = []
    ocr: dict[int, str] = {}
    with pdfplumber.open(path) as pdf:
        first, last = rules.pages or (1, len(pdf.pages))
        numbers = range(first, last + 1)
        todo = [n for n in numbers if needs_ocr(pdf.pages[n - 1], scanned)]
        if todo:
            stubs = [PageExtraction(n, "", "", 0, 0.0, needs_ocr=True) for n in todo]
            ocr_pages(path, stubs)
            ocr = {p.page: p.ocr_text or "" for p in stubs}
        for n in numbers:
            if n in ocr:
                page_items = [ln for ln in ocr_lines(ocr[n], n) if not rules.is_noise(ln.text)]
            else:
                page_items = _digital_page(pdf.pages[n - 1], spec, rules)
            if rules.page_number_last:
                text_lines = [i for i, it in enumerate(page_items) if isinstance(it, Line) and it.text]
                if text_lines and re.fullmatch(r"\d{1,3}", page_items[text_lines[-1]].text):
                    del page_items[text_lines[-1]]
            pages.append(page_items)
    size = body_size([it for page_items in pages for it in page_items])
    for page_items in pages:
        page_items = _with_footnotes(page_items, size)
        body = [it for it in page_items if not (isinstance(it, Line) and it.note)]
        if notes:
            k = notes_position(items, body)
            body[k:k] = notes
        items += body
        notes = note_block([it for it in page_items if isinstance(it, Line) and it.note])
    items += notes
    for i, it in enumerate(items):
        if isinstance(it, Line) and rules.is_end(it.text):
            return items[:i]
    return items


def _digital_page(page: pdfplumber.page.Page, spec: DocSpec, rules: DocRules) -> list[Line | TableItem]:
    regs = page_regions(page, spec.layout)
    tables = []
    for t in data_tables(page):
        r = table_region(t, regs)
        if r is not None and regs[r].kind == "box" and rules.skip_boxes:
            continue
        tables.append((r or 0, t))
    lines = [ln for ln in page_lines(page, spec.layout, [t for _, t in tables], rules.skip_boxes)
             if not rules.is_noise(ln.text)]
    items: list[Line | TableItem] = list(lines)
    for region, t in sorted(tables, key=lambda rt: (rt[0], rt[1].bbox[1]), reverse=True):
        before = [ln for ln in lines if ln.region == region and ln.bottom <= t.bbox[1] + 1]
        context, source, rows = table_context(t, before)
        same_column = [o for r, o in tables if r == region]
        far = far_paragraph(before, t, same_column) if source == "none" else []
        item = TableItem(t, context, source, rows, far=far)
        # after the last line of its region that starts above the table
        pos = max((k + 1 for k, it in enumerate(items)
                   if isinstance(it, Line) and it.region == region and it.top < t.bbox[1]), default=None)
        if pos is None:
            pos = next((k for k, it in enumerate(items) if isinstance(it, Line) and it.region >= region), len(items))
        items.insert(pos, item)
    return items


# ---------- units ----------

def body_size(items: list[Line | TableItem]) -> float | None:
    sizes = collections.Counter()
    for it in items:
        if isinstance(it, Line) and it.size:
            sizes[it.size] += len(it.text)
    return sizes.most_common(1)[0][0] if sizes else None


def _styled(line: Line, style: str, body: float | None) -> bool:
    if style == "none":
        return True
    if style == "caps":
        letters = re.sub(r"[^A-Za-zÁÉÍÓÚÑáéíóúñ]", "", line.text.split("(")[0])
        return bool(letters) and letters == letters.upper()
    if line.size is None:
        return False
    larger = body is not None and line.size >= body + STYLE_SIZE_STEP
    bold = line.bold or line.title_bold
    return {"larger": larger, "bold": bold, "styled": larger or bold}[style]


def heading_of(line: Line, rules: DocRules, body: float | None):
    if LIST_ITEM.match(line.text):                     # "a) …", "b. …", "i) …" are never a title
        return None
    for h in rules.heading_patterns():
        if h.pattern.fullmatch(line.text) and _styled(line, h.style, body):
            return h
    return None


def heading_level(line: Line, rules: DocRules, body: float | None) -> int | None:
    h = heading_of(line, rules, body)
    return h.level if h else None


def ends_open(text: str) -> bool:
    """The line stops in the middle of a title: last word is a lowercase article, preposition or conjunction, or ends
    in a hyphen. Capitals ("IMPUESTO A LA RENTA") are left to the all-caps rule."""
    words = text.rstrip().split()
    return bool(words) and (words[-1] in OPEN_WORDS or words[-1].endswith("-"))


def _continues_heading(head: Line, nxt: Line, level: int, rules: DocRules, body: float | None,
                       style: str = "none") -> bool:
    """A heading wrapped on two lines: for norms, an all-caps line after a part or chapter; for guides, the next
    line in the same style right below it."""
    if not nxt.text or heading_level(nxt, rules, body) is not None or nxt.page != head.page:
        return False
    close = head.bottom is None or nxt.top is None or nxt.top - head.bottom <= max(head.height, 1.0)
    if rules.kind == "norm":
        if level <= 1 and re.search(r"[A-ZÁÉÍÓÚÑ]", nxt.text) is not None and nxt.text == nxt.text.upper():
            return True
        if head.bold and nxt.bold and head.size == nxt.size and close:      # article title on two bold lines
            return True
        return ends_open(head.text)                                         # also without style (OCR)
    bold = head.bold or (style in ("bold", "styled") and head.title_bold)  # a bold title: its next line, in bold
    if head.size is None or nxt.size is None or abs(head.size - nxt.size) > 0.3 or bold != nxt.bold:
        return False
    if style == "caps" and not _styled(nxt, "caps", body):
        return False
    return nxt.top - head.bottom <= max(head.height, 1.0)


def open_parens(text: str) -> int:
    """Parentheses still open at the end of text. Inside an open one, a bare "c)" or "ii)" is a reference to a
    subsection ("inciso c) del artículo"), not its closing; "(c)" is a pair."""
    depth = 0
    for m in PAREN_TOKEN.finditer(text):
        tok = m.group()
        if tok == "(":
            depth += 1
        elif tok == ")":
            depth = max(depth - 1, 0)
    return depth


def _wraps_guide_title(title: str, head: Line, nxt: Line, rules: DocRules, body: float | None) -> bool:
    """A guide title that goes on in another style (a bold item whose second line is regular, a caps title whose
    parenthesis is not): an open parenthesis (its line may be up to SMALLER_REF_PT smaller), a final comma, a last
    word that cannot close a title, or a line with no final punctuation followed by a lowercase one. A list item
    ("a)", "b.") is never part of the title, unless it is inside an open parenthesis."""
    if not nxt.text or heading_level(nxt, rules, body) is not None or nxt.page != head.page:
        return False
    in_paren = open_parens(title) > 0
    if head.size is not None and nxt.size is not None:
        smaller = head.size - nxt.size
        if smaller < -0.3 or smaller > SMALLER_REF_PT or (smaller > 0.3 and not in_paren):
            return False
    if head.bottom is not None and nxt.top is not None and nxt.top - head.bottom > max(head.height, 1.0):
        return False
    if in_paren:
        return True
    if LIST_ITEM.match(nxt.text):
        return False
    if title.rstrip().endswith(","):
        return True
    return ends_open(title) or (title.rstrip()[-1:] not in TITLE_END and nxt.text[0].islower())


def _in_unit(para: list[Line], unit: Unit) -> bool:
    """Every line of para is in the unit's body: same section as a table found now, and no title among or after them
    (a heading starts a new unit and is not a body line). Lines are matched by position: footnote marking copies them."""
    key = lambda ln: (ln.page, ln.top, ln.bottom, ln.x0)
    body = {key(ln) for ln in unit.lines()}
    return all(key(ln) in body for ln in para)


def parse_units(items: list[Line | TableItem], rules: DocRules) -> list[Unit]:
    body = body_size(items)
    root = [rules.short] + ([rules.first_part] if rules.first_part else [])
    stack: dict[int, str] = {}
    units = [Unit(root + ([INTRO] if rules.kind != "whole" else []), 99)]
    i = 0
    while i < len(items):
        it = items[i]
        i += 1
        if isinstance(it, TableItem):
            it.route = units[-1].route
            if it.far and _in_unit(it.far, units[-1]):
                it.context, it.context_source = paragraph_context(it.far), "above_far"
            units[-1].tables.append(it)
            continue
        if not it.text:
            units[-1]._break = True
            continue
        h = heading_of(it, rules, body) if rules.kind != "whole" else None
        level = h.level if h else None
        if level is None:
            units[-1].add(it)
            continue
        text, last, extra = it.text, it, 0
        while i < len(items) and extra < MAX_HEADING_LINES - 1 and isinstance(items[i], Line) \
                and _continues_heading(last, items[i], level, rules, body, h.style):
            text, last, extra, i = f"{text} {items[i].text}", items[i], extra + 1, i + 1
        wrapped = 0
        while rules.kind == "guide" and i < len(items) and wrapped < MAX_GUIDE_WRAP_LINES \
                and isinstance(items[i], Line) and _wraps_guide_title(text, last, items[i], rules, body):
            text, last, wrapped, i = f"{text} {items[i].text}", items[i], wrapped + 1, i + 1
        stack = {lv: h for lv, h in stack.items() if lv < level}
        stack[level] = h.label or " ".join(text.split())
        base = [rules.short] if level == 0 or 0 in stack else root
        units.append(Unit(base + [stack[lv] for lv in sorted(stack)], level, " ".join(text.split())))
    return units


# ---------- chunks ----------

def vocabulary(items: list[Line | TableItem]) -> frozenset[str]:
    return frozenset(w.lower() for it in items if isinstance(it, Line) for w in re.findall(r"\w+", it.text))


def paragraph_texts(unit: Unit, vocab: frozenset[str]) -> list[str]:
    out = []
    for para in unit.paragraphs:
        text = ""
        for ln in para:
            text = join_wrapped(text, ln.text, vocab)
        out.append(text)
    return out


def _pieces(paragraph: str, budget: int) -> list[str]:
    """A paragraph over budget, cut between sentences; a sentence over budget, between words."""
    if count_tokens(paragraph) <= budget:
        return [paragraph]
    out = []
    for sentence in re.split(r"(?<=[.;:])\s+(?=[A-ZÁÉÍÓÚÑ0-9(•¿¡\-])", paragraph):
        if count_tokens(sentence) <= budget:
            out.append(sentence)
            continue
        words, cur = sentence.split(), []
        for w in words:
            if cur and count_tokens(" ".join(cur + [w])) > budget:
                out.append(" ".join(cur))
                cur = []
            cur.append(w)
        out.append(" ".join(cur))
    return out


def split_paragraphs(paragraphs: list[str], budget: int, overlap: int = config.CHUNK_OVERLAP_TOKENS) -> list[list[str]]:
    """Groups of paragraphs within budget tokens; each group after the first starts with the last paragraphs of the
    previous one, up to overlap tokens. Never cuts a paragraph unless it is over budget by itself."""
    pieces = [p for para in paragraphs for p in _pieces(para, budget)]
    groups, cur = [], []
    for piece in pieces:
        if cur and count_tokens("\n".join(cur + [piece])) > budget:
            groups.append(cur)
            tail = []
            for q in reversed(cur):
                if count_tokens("\n".join([q] + tail)) > overlap:
                    break
                tail.insert(0, q)
            cur = tail if tail != cur and count_tokens("\n".join(tail + [piece])) <= budget else []
        cur.append(piece)
    if cur:
        groups.append(cur)
    return groups


def merged_route(first: list[str], second: list[str]) -> list[str]:
    """The route of two sections joined: the one that holds the other (a parent taking in its child keeps its route),
    else their common parent (2.1 + 2.2 -> 2.), never the route of just one of two sisters."""
    if second[:len(first)] == first and first[-1] != INTRO:
        return first
    if first[:len(second)] == second:
        return second
    common = []
    for x, y in zip(first, second):
        if x != y:
            break
        common.append(x)
    return common if first[-1] != INTRO else second


def merge_short(units: list[Unit], paras: list[list[str]], rules: DocRules) -> list[tuple[Unit, list[str]]]:
    """Guides: a section under CHUNK_MIN_TOKENS joins the next one of the same top-level section; the route kept is
    the one that holds both (merged_route). Unlike the previous project, never across top-level sections (#6: 1.2
    would take 2.1)."""
    out: list[tuple[Unit, list[str]]] = []
    carry: tuple[Unit, list[str]] | None = None
    kept = [(u, ps) for u, ps in zip(units, paras) if ps or u.tables]       # headings with nothing under them
    for unit, ps in kept:
        if carry and carry[0].route[:2] != unit.route[:2]:
            out.append(carry)
            carry = None
        if carry:
            prev, prev_ps = carry
            head = [unit.heading] if unit.heading else []
            route = merged_route(prev.route, unit.route)
            merged = Unit(route, min(prev.level, unit.level), prev.heading, prev.paragraphs + unit.paragraphs,
                          prev.tables + unit.tables)
            unit, ps, carry = merged, prev_ps + head + ps, None
        short = count_tokens("\n".join(ps)) < config.CHUNK_MIN_TOKENS
        if rules.kind == "guide" and short and unit is not kept[-1][0]:
            carry = (unit, ps)
            continue
        out.append((unit, ps))
    if carry:
        out.append(carry)
    return out


def group_pages(group: list[str], texts: list[str], pages_of: list[list[int]], last: int = 0) -> tuple[list[int], int]:
    """The pages of the text of one part: those of the paragraphs its pieces come from. A piece is found in the
    paragraph that contains it nearest to the last one used (a repeated text, an overlap). Returns the pages and the
    index of the last paragraph used; no pages when no piece is found (a heading taken in by a merge)."""
    pages: set[int] = set()
    for piece in group:
        found = [i for i, t in enumerate(texts) if piece in t]
        if found:
            last = min(found, key=lambda i: (abs(i - last), i))
            pages.update(pages_of[last])
    return sorted(pages), last


def chunk_document(spec: DocSpec, path: Path | None = None, rules: DocRules | None = None) -> list[dict]:
    rules = rules or RULES[spec.num]
    items = read_items(spec, rules, path)
    vocab = vocabulary(items)
    units = parse_units(items, rules)
    paras = [paragraph_texts(u, vocab) for u in units]
    label = f"{rules.short} (#{spec.num})"
    chunks: list[dict] = []

    def emit(kind: str, text: str, unit: Unit, pages: list[int], sources: set[str], **extra) -> dict:
        # personal data out before anything is counted or indexed (src/pii.py, docs/exp-pii-masking.md)
        span = range(min(pages), max(pages) + 1)
        text = mask(text, spec.doc_id, span)
        unit = Unit([mask(r, spec.doc_id, span) for r in unit.route], unit.level)
        if extra.get("context"):
            extra["context"] = mask(extra["context"], spec.doc_id, span)
        if "table_rows" in extra:
            extra["table_rows"] = [[mask(c, spec.doc_id, span) for c in row] for row in extra["table_rows"]]
            text, extra["table_rows"] = mask_table(text, extra["table_rows"])
        chunk = {"chunk_id": f"{spec.doc_id}-{len(chunks) + 1:04d}", "doc_id": spec.doc_id, "num": spec.num,
                 "title": spec.title, "kind": kind, "route": " > ".join(unit.route), "unit": unit.route[-1],
                 "page_start": min(pages), "page_end": max(pages),
                 "source": "/".join(sorted(sources)), "scanned": spec.scanned, "layout": spec.layout,
                 "text": text, "n_tokens": count_tokens(text), **extra}
        chunks.append(chunk)
        return chunk

    for unit, ps in merge_short(units, paras, rules):
        route = " > ".join(unit.route)
        lines = unit.lines()
        sources = {ln.source for ln in lines} or {"pdfplumber"}
        text_chunks = []
        if ps:
            if count_tokens(route + "\n" + "\n".join(ps)) <= config.CHUNK_MAX_TOKENS:
                groups = [ps]
            else:
                groups = split_paragraphs(ps, config.CHUNK_MAX_TOKENS - count_tokens(route + " (parte 10)") - 4)
            texts = paragraph_texts(unit, vocab)
            pages_of = [[ln.page for ln in para] for para in unit.paragraphs]
            last = 0
            for k, group in enumerate(groups, 1):
                head = route if len(groups) == 1 else f"{route} (parte {k})"
                pages, last = group_pages(group, texts, pages_of, last)
                text_chunks.append(emit("text", head + "\n" + "\n".join(group), unit,
                                        pages or [ln.page for ln in lines],
                                        sources, part=k, parts=len(groups), tables=[],
                                        _at=(lines[0].page, lines[0].top) if lines else None))
        for item in unit.tables:
            t = item.table
            t_route = item.route or unit.route
            texts = table_chunks(" > ".join(t_route), label, t, item.context, item.rows)
            ids = []
            for k, text in enumerate(texts, 1):
                c = emit("table", text, Unit(t_route, unit.level), [t.page], {"pdfplumber"}, part=k, parts=len(texts),
                         table={"page": t.page, "index": t.index, "bbox": [round(v, 1) for v in t.bbox]},
                         context=item.context, context_source=item.context_source,
                         table_rows=[[" ".join((c or "").split()) for c in r] for r in item.rows])
                ids.append(c["chunk_id"])
            for tc in text_chunks:
                tc["tables"] += ids
    return merge_tiny(chunks)


def _joined(target: dict, body: str, before: bool) -> str:
    """The target's text with a body added at its end, or right before its content (after the route line; for a
    table, after its header block)."""
    if not before:
        return f"{target['text']}\n{body}"
    head, sep, rest = target["text"].partition("\n\n" if target["kind"] == "table" else "\n")
    return f"{head}{sep}{body}\n{rest}" if target["kind"] != "table" else f"{head}\n{body}{sep}{rest}"


def merge_tiny(chunks: list[dict], tiny: int = config.CHUNK_TINY_TOKENS) -> list[dict]:
    """A chunk under `tiny` tokens joins the next chunk of its section (same route), or the previous one if it is the
    last; never past CHUNK_MAX_TOKENS. Its text goes where it was on the page: a text below a table goes after the
    table's rows. The ids are numbered again."""
    out = list(chunks)
    for c in chunks:
        if c["n_tokens"] >= tiny or "\n" not in c["text"]:
            continue
        i = out.index(c)
        same = [k for k, o in enumerate(out) if o is not c and o["route"] == c["route"]]
        nxt = next((k for k in same if k > i), None)
        k = nxt if nxt is not None else next((k for k in reversed(same) if k < i), None)
        if k is None:
            continue
        target, body = out[k], c["text"].split("\n", 1)[1]
        before = k > i
        if target["kind"] == "table" and c.get("_at") and c["_at"][0] == target["table"]["page"]:
            before = c["_at"][1] is not None and c["_at"][1] < target["table"]["bbox"][1]
        text = _joined(target, body, before)
        if count_tokens(text) > config.CHUNK_MAX_TOKENS:
            continue
        target.update(text=text, n_tokens=count_tokens(text), page_start=min(target["page_start"], c["page_start"]),
                      page_end=max(target["page_end"], c["page_end"]))
        out.remove(c)
    ids = {}
    for n, c in enumerate(out, 1):
        old, c["chunk_id"] = c["chunk_id"], f"{c['doc_id']}-{n:04d}"
        ids[old] = c["chunk_id"]
        c.pop("_at", None)
    for c in out:
        if "tables" in c:
            c["tables"] = [ids[t] for t in c["tables"] if t in ids]
    return out


def indexable() -> list[DocSpec]:
    return [d for d in DOCS if d.indexed_path is not None]
