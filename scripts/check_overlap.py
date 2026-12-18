"""Are the questions of a new set too close to those of the dev set, of the blind set, or to each other?

    HF_HUB_OFFLINE=1 .venv/Scripts/python -m scripts.check_overlap [--questions eval/demo-set.xlsx]

A pair is flagged when the bge-m3 cosine of the two questions is >= COSINE_MIN, or when they share >= WORDS_MIN of the
content words of the shorter one (thresholds of docs/plan-demo-set.md, fixed before measuring). Prints ids and
similarities only, never a question: the blind set is not published. Exit 1 if any pair is flagged. No LLM.
"""
import argparse
from pathlib import Path
import re
import sys

import numpy as np
from openpyxl import load_workbook

from eval.compare import normalize
from src.config import ROOT, utf8_console

COSINE_MIN = 0.80
WORDS_MIN = 0.60
AGAINST = (ROOT / "eval" / "dev-set.xlsx", ROOT / "eval" / "blind-set.xlsx")
STOPWORDS = frozenset(
    "a al algo ante como con cual cuales cuando cuanta cuantas cuanto cuantos de del desde donde el ella en entre es esa "
    "ese eso esta estan estar este esto estoy fue ha hace hacer hasta hay la las le les lo los mas me mi mis muy nada no "
    "o otra otro para pero por porque puede puedo que quien se ser si sin sobre son soy su sus tambien te tengo tiene "
    "todo todos tu un una uno unos unas y ya yo".split())


def load_questions(path: Path) -> dict[str, str]:
    """id → question of every row, frozen or not."""
    rows = load_workbook(path, read_only=True).active.iter_rows(values_only=True)
    col = {h: i for i, h in enumerate(next(rows))}
    return {str(r[col["id"]]): r[col["question"]] for r in rows if r[col["id"]] is not None}


def content_words(question: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", normalize(question)) if w not in STOPWORDS}


def shared_words(a: str, b: str) -> float:
    """Share of the content words of the shorter question that the other one also has."""
    x, y = content_words(a), content_words(b)
    return len(x & y) / min(len(x), len(y)) if x and y else 0.0


def pairs(new: dict[str, str], other: dict[str, str] | None, cosine: np.ndarray) -> list[tuple[str, str, float, float]]:
    """(id, other id, cosine, shared words), closest first. other = None compares the new set with itself, each pair
    once."""
    theirs = new if other is None else other
    out = [(i, j, float(cosine[a, b]), shared_words(new[i], theirs[j]))
           for a, i in enumerate(new) for b, j in enumerate(theirs) if other is not None or a < b]
    return sorted(out, key=lambda p: p[2], reverse=True)


def flagged(pair: tuple[str, str, float, float]) -> bool:
    return pair[2] >= COSINE_MIN or pair[3] >= WORDS_MIN


def report(name: str, found: list[tuple[str, str, float, float]], show: int = 3) -> list[str]:
    """The flagged pairs, or the closest ones when there is none."""
    bad = [p for p in found if flagged(p)]
    head = f"{name}: {len(bad)} flagged of {len(found)} pairs" + ("" if bad else f"; the {show} closest:")
    return [head, *(f"  #{i} ~ #{j}  cosine {c:.2f}  words {w:.0%}" for i, j, c, w in bad or found[:show])]


def main() -> int:
    utf8_console()
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--questions", type=Path, default=ROOT / "eval" / "demo-set.xlsx")
    path = p.parse_args().questions
    if missing := [a.name for a in AGAINST if not a.exists()]:
        raise SystemExit(f"missing {', '.join(missing)}: the check would not be complete")
    from src.search import _embedder                    # loads the model: only when there is something to compare

    def embed(questions: dict[str, str]) -> np.ndarray:
        return np.asarray(_embedder().encode(list(questions.values()), normalize_embeddings=True), dtype=np.float64)

    new = load_questions(path)
    vectors, bad = embed(new), False
    for name, other in [*((a.name, load_questions(a)) for a in AGAINST), ("itself", None)]:
        found = pairs(new, other, vectors @ (vectors if other is None else embed(other)).T)
        print("\n".join(report(f"{path.name} vs {name}", found)))
        bad = bad or any(flagged(x) for x in found)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
