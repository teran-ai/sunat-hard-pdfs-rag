"""Calculation by code for the calc questions, before the LLM (docs/exp-calc.md, phase 1).

The LLM had the figures in its context and did not do the sum (dev-set Q4). Here a rule-based detector reads the
question; if it asks for the annual RMT tax on a stated net income, the tax is computed with Decimal from versioned
parameters, each with the chunk it comes from, and the result reaches the prompt as a block. With no match the block
is empty and the prompt is byte for byte the one without this module.

Closed catalogue: the RMT scale (D. Leg. 1269 art. 5) and UIT to soles. No deductible-expense limits.
"""
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
import re

CENT = Decimal("0.01")


@dataclass(frozen=True)
class Param:
    value: Decimal
    chunk_id: str        # chunk whose text carries the value (src/index); report_chunks checks it is still there
    pattern: str         # how the value is written in that chunk


PARAMS: dict[str, Param] = {
    "uit_2025": Param(Decimal("5350"), "cartilla-2025-0001", r"S/\s*5\s?350\b"),               # Cartilla p. 3
    "tramo_uit": Param(Decimal("15"), "dl1269-0007", r"Hasta\s+15\s+UIT"),                   # D. Leg. 1269 art. 5
    "tasa_tramo": Param(Decimal("0.10"), "dl1269-0007", r"Hasta\s+15\s+UIT\s*\|\s*10\s?%"),
    "tasa_exceso": Param(Decimal("0.295"), "dl1269-0007", r"M[áa]s\s+de\s+15\s+UIT\s*\|\s*29,50?\s?%"),
}
YEAR = 2025              # the only UIT in the corpus


def param_problems(texts: dict[str, str], params: dict[str, Param] = PARAMS) -> list[str]:
    """Names of the parameters whose value no longer appears in the text of their source chunk."""
    return [name for name, p in params.items()
            if not re.search(p.pattern, texts.get(p.chunk_id, ""), re.IGNORECASE)]


# ---------- amounts ----------

AMOUNT_RX = re.compile(r"(?:S/\.?\s?)?\d{1,3}(?:[ .,]\d{3})+(?:[.,]\d{1,2})?(?!\d)|S/\.?\s?\d+(?:[.,]\d{1,2})?(?!\d)")


def parse_amount(text: str) -> Decimal:
    """A Peruvian amount: "S/ 100 000", "S/ 1,234,567.89", "100.000,50", "S/100000". With both separators the last one
    is the decimal mark; with one, groups of three digits are thousands."""
    s = re.sub(r"^S/\.?\s?", "", text.strip()).replace(" ", "")
    if "," in s and "." in s:
        dec = "," if s.rfind(",") > s.rfind(".") else "."
        s = s.replace("." if dec == "," else ",", "").replace(dec, ".")
    elif "," in s or "." in s:
        sep = "," if "," in s else "."
        s = s.replace(sep, "") if re.fullmatch(rf"\d{{1,3}}(?:\{sep}\d{{3}})+", s) else s.replace(sep, ".")
    return Decimal(s)


def money(x: Decimal) -> str:
    """S/ 13 851,25: spaces for thousands, comma for decimals, as in the corpus."""
    whole, cents = f"{x.quantize(CENT, ROUND_HALF_UP):.2f}".split(".")
    return f"S/ {int(whole):,}".replace(",", " ") + f",{cents}"


def pct(x: Decimal) -> str:
    return f"{(x * 100).normalize():f}".replace(".", ",") + " %"


# ---------- catalogue ----------

def uit_a_soles(n: Decimal, params: dict[str, Param] = PARAMS) -> Decimal:
    return (n * params["uit_2025"].value).quantize(CENT, ROUND_HALF_UP)


@dataclass(frozen=True)
class TaxRMT:
    renta_neta: Decimal
    tramo: Decimal        # 15 UIT in soles
    base_1: Decimal
    impuesto_1: Decimal
    base_2: Decimal
    impuesto_2: Decimal
    total: Decimal


def impuesto_anual_rmt(renta_neta: Decimal, params: dict[str, Param] = PARAMS) -> TaxRMT:
    """10 % of the net income up to 15 UIT plus 29,5 % of the excess (D. Leg. 1269 art. 5)."""
    tramo = uit_a_soles(params["tramo_uit"].value, params)
    base_1, base_2 = min(renta_neta, tramo), max(renta_neta - tramo, Decimal(0))
    i1 = (base_1 * params["tasa_tramo"].value).quantize(CENT, ROUND_HALF_UP)
    i2 = (base_2 * params["tasa_exceso"].value).quantize(CENT, ROUND_HALF_UP)
    return TaxRMT(renta_neta, tramo, base_1, i1, base_2, i2, i1 + i2)


# ---------- detector ----------

ANNUAL_TAX_RX = re.compile(r"impuesto\s+anual|renta\s+anual|cu[áa]nto\s+(?:pago|pagar[ée]|debo\s+pagar)\s+de\s+impuesto"
                           r"|impuesto\s+a\s+la\s+renta\s+(?:anual|del\s+ejercicio)", re.IGNORECASE)
NET_INCOME_RX = re.compile(r"renta\s+neta", re.IGNORECASE)
OTHER_REGIME_RX = re.compile(r"r[ée]gimen\s+general|\bRER\b|r[ée]gimen\s+especial|\bN?RUS\b", re.IGNORECASE)
YEAR_RX = re.compile(r"\b(?:19|20)\d{2}\b")


def detect(question: str) -> Decimal | None:
    """The net income to compute the annual RMT tax on, or None. Only when the question asks for the annual tax,
    gives exactly one amount in soles and calls it net income ("renta neta"), names no other regime and no year but
    2025. An amount of income or sales is not net income: no calculation."""
    if not ANNUAL_TAX_RX.search(question) or not NET_INCOME_RX.search(question) or OTHER_REGIME_RX.search(question):
        return None
    if any(int(y) != YEAR for y in YEAR_RX.findall(question)):
        return None
    amounts = [m.group() for m in AMOUNT_RX.finditer(question)]
    return parse_amount(amounts[0]) if len(amounts) == 1 else None


# ---------- block for the prompt ----------

def block(question: str, cite: dict[str, str], params: dict[str, Param] = PARAMS) -> tuple[str, list[str], str]:
    """(block, source chunk ids, total) for the prompt; ("", [], "") with no calculation. cite maps a chunk id to its
    CITA. The block ends in a blank line so it sits right before "# CONTEXTO"."""
    renta = detect(question)
    if renta is None:
        return "", [], ""
    t = impuesto_anual_rmt(renta, params)
    uit, scale = cite[params["uit_2025"].chunk_id], cite[params["tasa_tramo"].chunk_id]
    lines = [
        "# CÁLCULO HECHO POR CÓDIGO",
        "Cifras calculadas por el sistema con los parámetros citados. Úsalas tal cual, sin recalcular, y cita sus "
        "fuentes.",
        f"Impuesto anual del Régimen MYPE Tributario sobre una renta neta de {money(renta)} (ejercicio {YEAR}):",
        f"- UIT {YEAR}: {money(params['uit_2025'].value)} {uit}",
        f"- Tramo: hasta {params['tramo_uit'].value} UIT = {money(t.tramo)} {scale}",
        f"- {pct(params['tasa_tramo'].value)} de {money(t.base_1)} = {money(t.impuesto_1)} {scale}",
        f"- {pct(params['tasa_exceso'].value)} del exceso, {money(t.base_2)} = {money(t.impuesto_2)} {scale}",
        f"- Impuesto anual: {money(t.total)}",
    ]
    sources = list(dict.fromkeys(params[n].chunk_id for n in params))
    return "\n".join(lines) + "\n\n", sources, money(t.total)


def total_in(answer_text: str, total: str) -> bool:
    """The total appears in the answer, whatever the separators ("13 851,25", "13,851.25", "13851")."""
    digits = lambda s: re.sub(r"[^\d]", "", s)
    return bool(total) and digits(total)[:-2] in digits(answer_text)
