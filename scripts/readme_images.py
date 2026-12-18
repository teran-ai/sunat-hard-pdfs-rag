"""Draw the images of the READMEs as SVG, from the published figures (web/data/): docs/img/<name>-<lang>-<theme>.svg.

No figure is written here: results, layers, experiments and extraction metrics are read from the JSON files that
scripts.export_web writes. Run it again after a new export; tests/test_readme_images.py fails if the images are old.
"""
import json
from html import escape
from pathlib import Path

from src.config import ROOT

DATA = ROOT / "web" / "data"
OUT = ROOT / "docs" / "img"
THEMES = {   # the tokens of the site (web/src/app/globals.css)
    "dark": dict(bg="#060b0c", card="#121f22", sunken="#0a1214", line="#2a3f43", fg="#f4f6f3", muted="#a7b8b9",
                 accent="#3fe0cf", soft="#0c3331", bronze="#c9b78f", ok="#22e07a", partial="#ffb800", fail="#ff4a3d"),
    "light": dict(bg="#f2efe7", card="#ffffff", sunken="#e9e5da", line="#d3cab8", fg="#071113", muted="#3f4c4f",
                  accent="#006b68", soft="#d5eeeb", bronze="#6a5630", ok="#0fa34a", partial="#b07a00", fail="#e5301f"),
}
SANS = "'Segoe UI',system-ui,-apple-system,'Helvetica Neue',Arial,sans-serif"
MONO = "ui-monospace,'Cascadia Mono',Consolas,Menlo,monospace"
LAYERS = ["extraction", "chunking", "retrieval", "generation"]
TEXT = {
    "en": dict(
        kicker="LOCAL RAG · GRADED BY HAND", title=["When the PDF is hard,", "where does the"], accent="answer get lost?",
        sub="SUNAT tax documents: scans, columns and tables.", official="Official PDF", ocr="What the OCR read",
        ruc="last digit of the RUC", lost="header lost: no date has an owner",
        once="ONCE, PER DOCUMENT", each="ON EVERY QUESTION",
        build=[("Extract", "text, columns, tables,", "OCR only for scans"), ("Clean", "° signs, footnotes,", "personal data"),
               ("Chunk", "by article or section;", "each table on its own"), ("Index", "bge-m3 embeddings", "in Chroma")],
        ask=[("Search", "exact cosine,", "50 candidates"), ("Rerank", "bge-reranker-v2-m3,", "top 10 + 2 extra"),
             ("Calculate", "the tax, in code,", "when there is an amount"), ("Answer", "gemma4:26b in Ollama,", "exact citations by code")],
        results="Three sets, never added up", sets=dict(blind="Blind set", dev="Development set", demo="Demo set"),
        notes=dict(blind="one run, not published", dev="used to tune the system", demo="one run, not blind"),
        ok="correct", partial="partial", fail="wrong", one={}, of="of",
        layers="Where each answer was lost", layer=dict(extraction="Extraction", chunking="Chunking", retrieval="Retrieval", generation="Generation"),
        layer_sub=dict(extraction="the PDF was misread", chunking="split between chunks", retrieval="never reached the model", generation="had it, answered badly"),
        layers_note="Partial and wrong answers by layer. The blind set is not broken down: its answers are not published.",
        progress="Development set, after each adopted change", start="Baseline",
        steps={"top10-ctx12k": ["Top 10", "chunks"], "above-far": ["Context", "of tables"], "calc-phase1": ["Tax", "in code"],
               "calc-phase2a": ["Pinned", "rates"], "table-notes": ["Notes", "in cells"], "definition-terms": ["Two-column", "definitions"]},
        reading="Reading the PDF: before and after", before="before", after="after",
        metrics={"ocr-numbers": ("OCR", "numbers kept, scanned decree"), "columns": ("Columns", "text in the right order, test document")}),
    "es": dict(
        kicker="RAG LOCAL · EVALUADO A MANO", title=["Cuando el PDF es difícil,", "¿dónde se pierde"], accent="la respuesta?",
        sub="Documentos de la SUNAT: escaneados, columnas y tablas.", official="PDF oficial", ocr="Lo que leyó el OCR",
        ruc="último dígito del RUC", lost="sin cabecera: ninguna fecha tiene dueño",
        once="UNA VEZ, POR DOCUMENTO", each="EN CADA PREGUNTA",
        build=[("Extraer", "texto, columnas, tablas;", "OCR solo en escaneados"), ("Limpiar", "signos °, notas al pie,", "datos personales"),
               ("Fragmentar", "por artículo o sección;", "cada tabla, aparte"), ("Indexar", "embeddings bge-m3", "en Chroma")],
        ask=[("Buscar", "coseno exacto,", "50 candidatos"), ("Reordenar", "bge-reranker-v2-m3,", "top 10 + 2 extra"),
             ("Calcular", "el impuesto, en código,", "si hay un monto"), ("Responder", "gemma4:26b en Ollama,", "citas exactas por código")],
        results="Tres sets, sin sumarlos", sets=dict(blind="Set ciego", dev="Set de desarrollo", demo="Set de demo"),
        notes=dict(blind="una corrida, no se publica", dev="usado para ajustar el sistema", demo="una corrida, no es ciego"),
        ok="aciertos", partial="parciales", fail="fallos", one=dict(ok="acierto", partial="parcial", fail="fallo"), of="de",
        layers="En qué capa se perdió cada respuesta", layer=dict(extraction="Extracción", chunking="Fragmentación", retrieval="Recuperación", generation="Generación"),
        layer_sub=dict(extraction="el PDF se leyó mal", chunking="partida entre fragmentos", retrieval="no llegó al modelo", generation="llegó y respondió mal"),
        layers_note="Parciales y fallos por capa. El set ciego no se desglosa: sus respuestas no se publican.",
        progress="Set de desarrollo, tras cada cambio adoptado", start="Línea base",
        steps={"top10-ctx12k": ["Top 10", "fragmentos"], "above-far": ["Contexto", "de tablas"], "calc-phase1": ["Impuesto", "en código"],
               "calc-phase2a": ["Tasas", "fijadas"], "table-notes": ["Notas", "en celdas"], "definition-terms": ["Definiciones", "en columnas"]},
        reading="Leer el PDF: antes y después", before="antes", after="después",
        metrics={"ocr-numbers": ("OCR", "números conservados, decreto escaneado"), "columns": ("Columnas", "texto en su orden, documento de prueba")}),
}


def load(name: str):
    return json.loads((DATA / f"{name}.json").read_text(encoding="utf-8"))


def rows(name: str) -> list[dict]:
    data = load(name)
    return data if isinstance(data, list) else next(v for v in data.values() if isinstance(v, list))


def text(x, y, s, size, fill, weight=400, anchor="start", font=SANS, spacing=0) -> str:
    extra = f' letter-spacing="{spacing}"' if spacing else ""
    return (f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" font-weight="{weight}" fill="{fill}" '
            f'text-anchor="{anchor}"{extra}>{escape(str(s))}</text>')


def rect(x, y, w, h, fill, stroke="none", r=14, dash="") -> str:
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<rect x="{round(x, 1)}" y="{y}" width="{round(w, 1)}" height="{h}" rx="{r}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="1.5"{d}/>')


def page(h: int, c: dict, title: str, body: list[str]) -> str:
    return "\n".join([f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 {h}" role="img">',
                      f"<title>{escape(title)}</title>", rect(1, 1, 1198, h - 2, c["bg"], c["line"], 22), *body, "</svg>", ""])


def banner(t: dict, c: dict) -> str:
    row = next(r for r in load("hard-pdfs")["star_case"]["rows"] if r["key"] == "demo-11")
    cells = [(k, v.split("°")[0]) for k, v in row["original"].items()][:6]
    good = next(i for i, (k, _) in enumerate(cells) if k == row["column"])
    b = [text(64, 104, t["kicker"], 17, c["bronze"], 600, font=MONO, spacing=3)]
    for i, line in enumerate(t["title"]):
        b.append(text(62, 172 + i * 60, line, 50, c["fg"], 800, spacing=-1.5))
    b += [text(62, 292, t["accent"], 50, c["accent"], 800, spacing=-1.5), text(64, 350, t["sub"], 21, c["muted"])]
    b.append(rect(690, 50, 450, 320, c["card"], c["line"], 20))
    for top, label, note, lost in ((86, t["official"], t["ruc"], False), (232, t["ocr"], t["lost"], True)):
        b += [text(716, top, label, 17, c["fg"], 700), text(716, top + 21, note, 14, c["fail"] if lost else c["muted"])]
        for i, (digits, day) in enumerate(cells):
            x, hit = 716 + i * 67, i == (0 if lost else good)
            b += [rect(x, top + 33, 60, 34, c["sunken"], c["fail"] if lost else c["line"], 7, "4 4" if lost else ""),
                  text(x + 30, top + 56, "?" if lost else digits.replace(" y ", "·"), 16, c["fail"] if lost else c["muted"], 700, "middle", MONO)]
            tone = c["fail"] if lost else c["ok"]
            b += [rect(x, top + 72, 60, 34, c["sunken"], tone if hit else c["line"], 7),
                  text(x + 30, top + 95, day + ("*" if lost else "°"), 16, tone if hit else c["fg"], 700, "middle", MONO)]
    return page(420, c, " ".join([*t["title"], t["accent"]]), b)


def pipeline(t: dict, c: dict) -> str:
    b = []
    for top, label, steps, first in ((40, t["once"], t["build"], 1), (252, t["each"], t["ask"], 5)):
        b.append(text(48, top + 14, label, 16, c["bronze"], 600, font=MONO, spacing=3))
        for i, (name, l1, l2) in enumerate(steps):
            x, y = 48 + i * 282, top + 34
            b += [rect(x, y, 258, 138, c["card"], c["line"], 18),
                  f'<circle cx="{x + 36}" cy="{y + 38}" r="18" fill="{c["soft"]}" stroke="{c["accent"]}" stroke-width="2"/>',
                  text(x + 36, y + 44, first + i, 17, c["accent"], 700, "middle", MONO),
                  text(x + 66, y + 45, name, 22, c["fg"], 700), text(x + 20, y + 87, l1, 17, c["muted"]), text(x + 20, y + 111, l2, 17, c["muted"])]
            if i < 3:
                b.append(f'<path d="M{x + 262} {y + 69}h14m-5 -5l5 5l-5 5" fill="none" stroke="{c["accent"]}" stroke-width="2"/>')
    return page(462, c, f'{t["once"]} / {t["each"]}', b)


def results(t: dict, c: dict) -> str:
    ev, b = load("evaluation"), [text(48, 62, t["results"], 28, c["fg"], 800, spacing=-0.5)]
    for i, key in enumerate(("blind", "demo", "dev")):
        s, x = ev[key], 48 + i * 376
        b += [rect(x, 92, 352, 232, c["card"], c["line"], 18), text(x + 24, 130, t["sets"][key], 20, c["fg"], 700),
              text(x + 24, 154, t["notes"][key], 16, c["muted"]), text(x + 24, 222, s["ok"], 58, c["fg"], 800, spacing=-2),
              text(x + 34 + 33 * len(str(s["ok"])), 222, f'{t["of"]} {s["questions"]}', 25, c["muted"], 600)]
        at, usable = x + 24, 304 - 8
        for tone in ("ok", "partial", "fail"):
            w = usable * s[tone] / s["questions"]
            b.append(rect(at, 246, w, 12, c[tone], r=6))
            at += w + 4
        for j, tone in enumerate(("ok", "partial", "fail")):
            lx = x + 30 + j * 104
            b += [f'<circle cx="{lx}" cy="288" r="5" fill="{c[tone]}"/>', text(lx + 11, 293, f"{s[tone]} {t['one'].get(tone, t[tone]) if s[tone] == 1 else t[tone]}", 15, c["fg"])]
    return page(356, c, t["results"], b)


def layers(t: dict, c: dict) -> str:
    qs, b = rows("questions"), [text(48, 62, t["layers"], 28, c["fg"], 800, spacing=-0.5)]
    for i, layer in enumerate(LAYERS):
        x = 48 + i * 282
        b += [rect(x, 92, 258, 214, c["card"], c["line"], 18), text(x + 22, 130, t["layer"][layer], 21, c["fg"], 700),
              text(x + 22, 155, t["layer_sub"][layer], 16, c["muted"])]
        for j, key in enumerate(("dev", "demo")):
            lost, y = [q["verdict"] for q in qs if q["set"] == key and q["layer"] == layer], 196 + j * 56
            b += [text(x + 22, y, t["sets"][key], 15, c["muted"]),
                  text(x + 236, y + 4, len(lost), 25, c["fg"] if lost else c["muted"], 800, "end")]
            for k, verdict in enumerate(sorted(lost, reverse=True)):
                b.append(rect(x + 22 + k * 30, y + 12, 24, 10, c[verdict], r=5))
    b += [f'<circle cx="54" cy="336" r="5" fill="{c["partial"]}"/>', text(65, 341, t["partial"], 15, c["fg"]),
          f'<circle cx="150" cy="336" r="5" fill="{c["fail"]}"/>', text(161, 341, t["fail"], 15, c["fg"]),
          text(232, 341, t["layers_note"], 15, c["muted"])]
    return page(368, c, t["layers"], b)


def scores() -> list[tuple[str, list[int]]]:
    """The graded development set at the baseline and after every adopted change that moved it, in order."""
    graded = [e for e in rows("experiments") if e["decision"] == "adopted" and e["metric"].startswith("calificación manual")]
    split = lambda s: [int(n) for n in s.split("/")]
    out = [("start", split(graded[0]["before"]))]
    for e in graded:
        assert split(e["before"]) == out[-1][1], f'{e["id"]} does not start where the previous change ended'
        if split(e["after"]) != out[-1][1]:
            out.append((e["id"], split(e["after"])))
    return out


def progress(t: dict, c: dict) -> str:
    steps, b = scores(), [text(48, 62, t["progress"], 28, c["fg"], 800, spacing=-0.5)]
    gap = 1104 / len(steps)
    for i, (key, values) in enumerate(steps):
        x, y, unit = 48 + i * gap + (gap - 92) / 2, 386, 16
        for tone, n in zip(("ok", "partial", "fail"), values):
            h = n * unit - 3
            y -= n * unit
            b += [rect(x, y, 92, h, c[tone], r=5), text(x + 46, y + h / 2 + 5.5, n, 15, c["bg"], 800, "middle")]
        for j, line in enumerate(t["steps"][key] if key != "start" else [t["start"]]):
            b.append(text(x + 46, 412 + j * 20, line, 15.5, c["muted"], 400, "middle"))
    for j, tone in enumerate(("ok", "partial", "fail")):
        b += [f'<circle cx="{852 + j * 106}" cy="56" r="5" fill="{c[tone]}"/>', text(863 + j * 106, 61, t[tone], 15, c["fg"])]
    return page(458, c, t["progress"], b)


def reading(t: dict, c: dict) -> str:
    problems = {p["id"]: p for p in load("hard-pdfs")["problems"]}
    b = [text(48, 62, t["reading"], 28, c["fg"], 800, spacing=-0.5)]
    for i, (key, (name, what)) in enumerate(t["metrics"].items()):
        p, x = problems[key], 48 + i * 564
        b += [rect(x, 92, 540, 190, c["card"], c["line"], 18), text(x + 24, 130, name, 21, c["fg"], 700), text(x + 24, 155, what, 16, c["muted"])]
        for j, (label, value, tone) in enumerate(((t["before"], p["before"], c["muted"]), (t["after"], p["after"], c["accent"]))):
            y, share = 190 + j * 46, float(value.split()[0].replace(",", ".")) / 100
            shown = value if t is TEXT["es"] else value.replace(",", ".").replace(" ", "").replace("\u00a0", "")
            b += [text(x + 24, y + 12, label, 16, c["muted"]), rect(x + 100, y, 300, 14, c["sunken"], r=7), rect(x + 100, y, 300 * share, 14, tone, r=7),
                  text(x + 516, y + 15, shown, 25, c["fg"] if j else c["muted"], 800, "end")]
    return page(314, c, t["reading"], b)


DRAW = {"banner": banner, "pipeline": pipeline, "results": results, "layers": layers, "progress": progress, "reading": reading}


def images() -> dict[str, str]:
    return {f"{name}-{lang}-{theme}.svg": draw(TEXT[lang], colors)
            for name, draw in DRAW.items() for lang in TEXT for theme, colors in THEMES.items()}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, svg in images().items():
        Path(OUT / name).write_text(svg, encoding="utf-8", newline="\n")
    print(f"{len(images())} images -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
