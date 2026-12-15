# Reporte de extracción

Generado el 2026-12-15 con `python -m scripts.extraction_report`. **No editar a mano.** Solo métricas: los textos
extraídos quedan en `data/processed/extraction/` (fuera de git).

## Cómo se mide

- **Archivo analizado:** el que se indexaría. Para el #2 y el #5 es el escaneado sintético de `data/scanned/`; el
  #3 es el fixture de columnas y no se indexa.
- **Página vacía (⚠️):** menos de 50 caracteres con pdfplumber.
- **OCR:** Tesseract 5.4.0.20240606 (`spa`), página renderizada a 200 dpi. Se aplica a
  todas las páginas de los escaneados, a las páginas vacías y a las que tienen más de 50,0 % de su área en imágenes.
- **Tablas:** `find_tables()` de pdfplumber con la configuración por defecto (bordes dibujados).
- **Columnas:** el #3 y el #4 llevan `layout="columns"` en `src/corpus.py`: su texto de pdfplumber se lee
  columna por columna (`src/columns.py`). Es un flag por documento, sin autodetección.
- **CER / WER:** OCR del escaneado frente al texto del original oficial (pdfplumber), página por página y por
  documento. Primero normalizando solo espacios; después ("norm.") además en minúsculas, sin tildes y sin
  puntuación.
- **Recall de números:** % de los números y fechas del original que aparecen en el OCR, sin importar el orden
  y contando repeticiones (normalizados: 1 000 = 1000, 29,50 = 29.50, 15/02 = 15-02). Un decimal del OCR
  ("0,1") solo cuenta como decimal si el original lo tiene; si no, sus dígitos cuentan por separado.
- **Ojo con el #5:** es una tabla. Si el OCR la lee en otro orden que el original, el CER y el WER suben aunque
  cada celda esté bien; por eso el recall de números es la cifra más útil ahí.

## Resumen por documento

| # | Rol | Archivo analizado | Págs. | Vacías | Chars pypdf | Chars pdfplumber | Tablas | Págs. OCR | Chars OCR | CER | WER | CER norm. | WER norm. | Recall sin corr. | Recall números |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| #1 | indexable | `raw/rmt-dl1269-sunat.pdf` | 11 | 0 | 19 801 | 19 222 | 1 | 0 | 0 | — | — | — | — | — | — |
| #2 | indexable (escaneado) | `scanned/rmt-ds403-2016-ef-reglamento.pdf` | 9 | 9 | 0 | 0 | 0 | 9 | 17 980 | 0,4 % | 2,1 % | 0,3 % | 1,6 % | 74,0 % (91/123) | 97,6 % (120/123) |
| #3 | fixture | `raw/rmt-dl1269-el-peruano.pdf` | 4 | 0 | 25 522 | 25 096 | 1 | 0 | 0 | — | — | — | — | — | — |
| #4 | indexable | `raw/rs386-2025-cronograma-renta-anual-2025.pdf` | 3 | 0 | 18 028 | 17 738 | 2 | 0 | 0 | — | — | — | — | — | — |
| #5 | indexable (escaneado) | `scanned/rs281-2022-anexo1-cronograma-mensual.pdf` | 1 | 1 | 0 | 0 | 0 | 1 | 3 700 | 10,1 % | 26,8 % | 7,1 % | 13,6 % | 92,3 % (96/104) | 92,3 % (96/104) |
| #6 | indexable | `raw/carpeta-tributaria-rmt.pdf` | 20 | 1 | 24 389 | 24 221 | 18 | 4 | 3 948 | — | — | — | — | — | — |
| #7 | indexable | `raw/cartilla-tercera-categoria-2025.pdf` | 72 | 0 | 211 521 | 208 303 | 56 | 1 | 75 | — | — | — | — | — | — |
| #8 | indexable | `raw/caso-practico-rmt.pdf` | 20 | 0 | 32 440 | 31 619 | 29 | 1 | 171 | — | — | — | — | — | — |

## Corrección del ° tras "artículo" (adoptada)

Tesseract lee el ° de "artículo 85°" como `9` o `%`. `src/ocr_fix.py` lo repone **solo en el texto que pasó
por OCR**, nunca en una capa de texto digital (lo garantiza `tests/test_extract.py`). "Recall sin corr." es
la salida de Tesseract tal cual; "Recall números", con la corrección.
Reglas generales: el número tras "artículo" que termina en 9 o %; el segundo de "artículos 78° y 849" (9, 0
o %, si queda mayor que el primero), y "N9" + espacio + número → "N°". Las dos últimas (2026-12-15) no
cambian nada en el texto de ningún original digital.

- **#2:** 74,0 % (91/123) sin corrección → 97,6 % (120/123) con corrección.
- **#5:** 92,3 % (96/104) sin corrección → 92,3 % (96/104) con corrección.
- **Riesgo de sobreajuste:** la regla se ajustó mirando los errores del mismo #2 con que se mide.
- **Caso conocido:** un número de artículo real que termina en 9 y se escribe sin ° ("artículo 119.", como
  en el original del #1) se cambiaría a "11°" si ese documento pasara por OCR.
- **Limitación conocida:** "artículo 8590" (85° en el #2) termina en 0 y no está en un plural: no se corrige.
- **Descartadas** (`docs/exp-ocr.md`): imagen 2x y `--psm` 4 / 6.

**Validación en un escaneado no visto (#1, misma receta y semilla, no se indexa):** 93,5 % (130/139) sin corrección → 97,1 % (135/139) con corrección; 23 reemplazos: 22 correctos, 1 falso, 0 indeterminados. La regla no se ajustó con este resultado.

## Defectos y limitaciones conocidas

- **#5, encabezados del RUC:** Tesseract no lee 8 dígitos de las celdas con fondo gris. Binarización Otsu y
  quitar el fondo gris se descartaron (`docs/exp-ocr-round2.md`): ninguna mantiene el recall del #2.
- **#4 p. 3, celda partida:** con la extracción por columnas, la celda de dos líneas "Buenos Contribuyentes y
  sujetos no obligados a inscribirse en el RUC" queda partida alrededor de su fecha. Sin corregir todavía.
- **Corrección del °:** cambia un "artículo 119." real sin ° (#1) si esa página pasa por OCR.

## Detalle por página

<details><summary><b>#1 · D. Leg. 1269, crea el RMT (versión SUNAT)</b> (<code>raw/rmt-dl1269-sunat.pdf</code>)</summary>

| Pág. | pypdf | pdfplumber | Tablas | % imagen | OCR | Chars OCR |
|---|---|---|---|---|---|---|
| 1 | 1 804 | 1 748 | 0 | 0,0 % | no | — |
| 2 | 2 213 | 2 128 | 0 | 0,0 % | no | — |
| 3 | 1 772 | 1 724 | 0 | 0,0 % | no | — |
| 4 | 1 817 | 1 759 | 1 | 0,0 % | no | — |
| 5 | 2 075 | 2 031 | 0 | 0,0 % | no | — |
| 6 | 2 427 | 2 362 | 0 | 0,0 % | no | — |
| 7 | 2 369 | 2 319 | 0 | 0,0 % | no | — |
| 8 | 1 933 | 1 882 | 0 | 0,0 % | no | — |
| 9 | 1 682 | 1 633 | 0 | 0,0 % | no | — |
| 10 | 1 342 | 1 290 | 0 | 0,0 % | no | — |
| 11 | 367 | 346 | 0 | 0,0 % | no | — |

</details>

<details><summary><b>#2 · D.S. 403-2016-EF, Reglamento del RMT</b> (<code>scanned/rmt-ds403-2016-ef-reglamento.pdf</code>)</summary>

| Pág. | pypdf | pdfplumber | Tablas | % imagen | OCR | Chars OCR | CER | WER | CER norm. | WER norm. | Recall sin corr. | Recall números |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 0 | 0 ⚠️ | 0 | 100,0 % | sí | 1 555 | 0,3 % | 1,7 % | 0,2 % | 1,3 % | 100,0 % (18/18) | 100,0 % (18/18) |
| 2 | 0 | 0 ⚠️ | 0 | 100,0 % | sí | 1 570 | 1,0 % | 4,2 % | 0,5 % | 2,7 % | 75,0 % (6/8) | 100,0 % (8/8) |
| 3 | 0 | 0 ⚠️ | 0 | 100,0 % | sí | 1 758 | 0,2 % | 1,0 % | 0,1 % | 0,7 % | 85,7 % (12/14) | 100,0 % (14/14) |
| 4 | 0 | 0 ⚠️ | 0 | 100,0 % | sí | 2 854 | 0,2 % | 0,9 % | 0,1 % | 0,7 % | 70,0 % (7/10) | 90,0 % (9/10) |
| 5 | 0 | 0 ⚠️ | 0 | 100,0 % | sí | 2 359 | 0,2 % | 1,0 % | 0,0 % | 0,2 % | 88,9 % (8/9) | 100,0 % (9/9) |
| 6 | 0 | 0 ⚠️ | 0 | 100,0 % | sí | 2 256 | 0,8 % | 2,6 % | 0,6 % | 2,5 % | 68,4 % (13/19) | 94,7 % (18/19) |
| 7 | 0 | 0 ⚠️ | 0 | 100,0 % | sí | 2 341 | 0,4 % | 2,1 % | 0,3 % | 1,8 % | 75,0 % (18/24) | 100,0 % (24/24) |
| 8 | 0 | 0 ⚠️ | 0 | 100,0 % | sí | 2 553 | 0,5 % | 2,6 % | 0,4 % | 2,3 % | 52,9 % (9/17) | 94,1 % (16/17) |
| 9 | 0 | 0 ⚠️ | 0 | 100,0 % | sí | 734 | 1,0 % | 5,0 % | 0,6 % | 3,3 % | 0,0 % (0/4) | 100,0 % (4/4) |

</details>

<details><summary><b>#3 · D. Leg. 1269, edición de El Peruano (copia del Congreso)</b> (<code>raw/rmt-dl1269-el-peruano.pdf</code>)</summary>

| Pág. | pypdf | pdfplumber | Tablas | % imagen | OCR | Chars OCR |
|---|---|---|---|---|---|---|
| 1 | 5 642 | 5 552 | 0 | 0,1 % | no | — |
| 2 | 7 020 | 6 901 | 1 | 0,1 % | no | — |
| 3 | 6 948 | 6 820 | 0 | 0,1 % | no | — |
| 4 | 5 912 | 5 823 | 0 | 0,1 % | no | — |

</details>

<details><summary><b>#4 · R.S. 386-2025/SUNAT, cronograma Renta Anual 2025</b> (<code>raw/rs386-2025-cronograma-renta-anual-2025.pdf</code>)</summary>

| Pág. | pypdf | pdfplumber | Tablas | % imagen | OCR | Chars OCR |
|---|---|---|---|---|---|---|
| 1 | 5 447 | 5 360 | 0 | 0,0 % | no | — |
| 2 | 6 835 | 6 714 | 0 | 0,0 % | no | — |
| 3 | 5 746 | 5 664 | 2 | 0,0 % | no | — |

</details>

<details><summary><b>#5 · R.S. 281-2022/SUNAT, Anexo I: cronograma mensual</b> (<code>scanned/rs281-2022-anexo1-cronograma-mensual.pdf</code>)</summary>

| Pág. | pypdf | pdfplumber | Tablas | % imagen | OCR | Chars OCR | CER | WER | CER norm. | WER norm. | Recall sin corr. | Recall números |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 0 | 0 ⚠️ | 0 | 100,0 % | sí | 3 700 | 10,1 % | 26,8 % | 7,1 % | 13,6 % | 92,3 % (96/104) | 92,3 % (96/104) |

</details>

<details><summary><b>#6 · Carpeta tributaria para nuevos inscritos – RMT</b> (<code>raw/carpeta-tributaria-rmt.pdf</code>)</summary>

| Pág. | pypdf | pdfplumber | Tablas | % imagen | OCR | Chars OCR |
|---|---|---|---|---|---|---|
| 1 | 23 | 23 ⚠️ | 1 | 84,1 % | sí | 27 |
| 2 | 1 055 | 1 048 | 0 | 0,0 % | no | — |
| 3 | 1 958 | 1 952 | 2 | 0,0 % | no | — |
| 4 | 1 420 | 1 410 | 0 | 0,0 % | no | — |
| 5 | 2 849 | 2 833 | 1 | 0,0 % | no | — |
| 6 | 855 | 848 | 1 | 24,5 % | no | — |
| 7 | 140 | 140 | 3 | 69,4 % | sí | 1 122 |
| 8 | 398 | 397 | 3 | 37,6 % | no | — |
| 9 | 399 | 399 | 0 | 59,1 % | sí | 1 436 |
| 10 | 343 | 342 | 0 | 57,9 % | sí | 1 363 |
| 11 | 247 | 246 | 0 | 33,4 % | no | — |
| 12 | 825 | 818 | 0 | 0,0 % | no | — |
| 13 | 2 358 | 2 345 | 0 | 0,0 % | no | — |
| 14 | 2 466 | 2 451 | 0 | 0,0 % | no | — |
| 15 | 1 025 | 1 019 | 1 | 28,2 % | no | — |
| 16 | 1 843 | 1 831 | 0 | 35,7 % | no | — |
| 17 | 3 296 | 3 260 | 1 | 0,0 % | no | — |
| 18 | 1 816 | 1 794 | 2 | 0,0 % | no | — |
| 19 | 987 | 979 | 2 | 5,4 % | no | — |
| 20 | 86 | 86 | 1 | 0,0 % | no | — |

</details>

<details><summary><b>#7 · Cartilla de instrucciones Rentas de 3.ª categoría 2025</b> (<code>raw/cartilla-tercera-categoria-2025.pdf</code>)</summary>

| Pág. | pypdf | pdfplumber | Tablas | % imagen | OCR | Chars OCR |
|---|---|---|---|---|---|---|
| 1 | 109 | 108 | 2 | 74,3 % | sí | 75 |
| 2 | 2 140 | 1 729 | 0 | 0,0 % | no | — |
| 3 | 3 852 | 3 693 | 0 | 0,0 % | no | — |
| 4 | 3 833 | 3 793 | 0 | 0,0 % | no | — |
| 5 | 2 843 | 2 820 | 0 | 0,0 % | no | — |
| 6 | 1 373 | 1 350 | 2 | 0,0 % | no | — |
| 7 | 1 428 | 1 416 | 0 | 0,0 % | no | — |
| 8 | 1 566 | 1 546 | 0 | 0,0 % | no | — |
| 9 | 3 359 | 3 327 | 0 | 0,0 % | no | — |
| 10 | 3 228 | 3 192 | 1 | 0,0 % | no | — |
| 11 | 3 412 | 3 375 | 0 | 0,0 % | no | — |
| 12 | 3 959 | 3 918 | 0 | 0,0 % | no | — |
| 13 | 2 047 | 2 020 | 2 | 0,0 % | no | — |
| 14 | 3 464 | 3 421 | 0 | 0,0 % | no | — |
| 15 | 2 602 | 2 568 | 1 | 0,0 % | no | — |
| 16 | 2 384 | 2 360 | 0 | 0,0 % | no | — |
| 17 | 2 806 | 2 755 | 1 | 0,0 % | no | — |
| 18 | 2 084 | 2 037 | 1 | 0,0 % | no | — |
| 19 | 1 862 | 1 839 | 1 | 0,0 % | no | — |
| 20 | 2 522 | 2 496 | 0 | 0,0 % | no | — |
| 21 | 4 250 | 4 206 | 0 | 0,0 % | no | — |
| 22 | 2 692 | 2 652 | 2 | 0,0 % | no | — |
| 23 | 2 995 | 2 925 | 3 | 0,0 % | no | — |
| 24 | 2 191 | 2 162 | 2 | 0,0 % | no | — |
| 25 | 3 557 | 3 518 | 1 | 0,0 % | no | — |
| 26 | 3 211 | 3 185 | 1 | 0,0 % | no | — |
| 27 | 2 327 | 2 307 | 2 | 0,0 % | no | — |
| 28 | 3 301 | 3 252 | 1 | 0,0 % | no | — |
| 29 | 2 118 | 2 071 | 3 | 0,0 % | no | — |
| 30 | 3 330 | 3 289 | 2 | 0,0 % | no | — |
| 31 | 3 577 | 3 543 | 1 | 0,0 % | no | — |
| 32 | 2 792 | 2 760 | 0 | 0,0 % | no | — |
| 33 | 3 302 | 3 282 | 2 | 0,0 % | no | — |
| 34 | 4 129 | 4 067 | 0 | 0,0 % | no | — |
| 35 | 4 254 | 4 217 | 0 | 0,0 % | no | — |
| 36 | 3 164 | 3 140 | 0 | 0,0 % | no | — |
| 37 | 3 978 | 3 920 | 2 | 0,0 % | no | — |
| 38 | 3 100 | 3 076 | 0 | 0,0 % | no | — |
| 39 | 3 684 | 3 643 | 1 | 0,0 % | no | — |
| 40 | 4 029 | 3 987 | 0 | 0,0 % | no | — |
| 41 | 3 387 | 3 353 | 1 | 0,0 % | no | — |
| 42 | 2 515 | 2 221 | 1 | 0,0 % | no | — |
| 43 | 3 783 | 3 752 | 1 | 0,0 % | no | — |
| 44 | 2 930 | 2 850 | 1 | 0,0 % | no | — |
| 45 | 3 057 | 3 030 | 1 | 0,0 % | no | — |
| 46 | 3 577 | 3 534 | 1 | 0,0 % | no | — |
| 47 | 2 357 | 2 309 | 1 | 0,0 % | no | — |
| 48 | 2 836 | 2 784 | 1 | 0,0 % | no | — |
| 49 | 2 953 | 2 896 | 1 | 0,0 % | no | — |
| 50 | 3 199 | 3 164 | 0 | 0,0 % | no | — |
| 51 | 3 856 | 3 812 | 0 | 0,0 % | no | — |
| 52 | 2 160 | 2 140 | 0 | 0,0 % | no | — |
| 53 | 3 132 | 3 096 | 1 | 0,0 % | no | — |
| 54 | 3 596 | 3 556 | 1 | 0,0 % | no | — |
| 55 | 3 409 | 3 381 | 1 | 0,0 % | no | — |
| 56 | 5 030 | 4 989 | 1 | 0,0 % | no | — |
| 57 | 2 705 | 2 682 | 0 | 0,0 % | no | — |
| 58 | 4 002 | 3 961 | 0 | 0,0 % | no | — |
| 59 | 4 401 | 4 362 | 0 | 0,0 % | no | — |
| 60 | 4 286 | 4 242 | 0 | 0,0 % | no | — |
| 61 | 4 631 | 4 591 | 0 | 0,0 % | no | — |
| 62 | 2 049 | 2 029 | 0 | 0,0 % | no | — |
| 63 | 3 177 | 3 154 | 1 | 0,0 % | no | — |
| 64 | 4 051 | 4 017 | 0 | 0,0 % | no | — |
| 65 | 3 566 | 3 532 | 0 | 0,0 % | no | — |
| 66 | 2 613 | 2 582 | 2 | 0,0 % | no | — |
| 67 | 2 111 | 2 091 | 1 | 0,0 % | no | — |
| 68 | 1 167 | 1 150 | 2 | 0,0 % | no | — |
| 69 | 917 | 899 | 0 | 0,0 % | no | — |
| 70 | 1 760 | 1 735 | 0 | 0,0 % | no | — |
| 71 | 1 350 | 1 340 | 2 | 14,2 % | no | — |
| 72 | 104 | 104 | 1 | 4,2 % | no | — |

</details>

<details><summary><b>#8 · Caso práctico RMT (Renta Anual)</b> (<code>raw/caso-practico-rmt.pdf</code>)</summary>

| Pág. | pypdf | pdfplumber | Tablas | % imagen | OCR | Chars OCR |
|---|---|---|---|---|---|---|
| 1 | 184 | 182 | 2 | 71,8 % | sí | 171 |
| 2 | 2 503 | 2 486 | 0 | 0,0 % | no | — |
| 3 | 2 089 | 2 070 | 1 | 0,0 % | no | — |
| 4 | 1 393 | 1 389 | 3 | 0,0 % | no | — |
| 5 | 2 594 | 2 568 | 1 | 0,0 % | no | — |
| 6 | 2 031 | 1 857 | 1 | 0,0 % | no | — |
| 7 | 2 391 | 2 370 | 1 | 0,0 % | no | — |
| 8 | 2 302 | 2 282 | 2 | 0,0 % | no | — |
| 9 | 2 174 | 2 154 | 1 | 0,0 % | no | — |
| 10 | 1 449 | 1 438 | 1 | 0,0 % | no | — |
| 11 | 1 824 | 1 807 | 1 | 0,0 % | no | — |
| 12 | 1 549 | 1 488 | 2 | 0,0 % | no | — |
| 13 | 1 839 | 1 756 | 1 | 0,0 % | no | — |
| 14 | 1 432 | 1 344 | 2 | 0,0 % | no | — |
| 15 | 1 143 | 1 095 | 3 | 0,0 % | no | — |
| 16 | 750 | 733 | 2 | 0,0 % | no | — |
| 17 | 1 952 | 1 799 | 2 | 0,0 % | no | — |
| 18 | 1 560 | 1 555 | 1 | 0,0 % | no | — |
| 19 | 1 185 | 1 150 | 1 | 0,0 % | no | — |
| 20 | 96 | 96 | 1 | 4,7 % | no | — |

</details>

Entorno: Python 3.14.6, pypdf 7.4.0, pdfplumber 0.11.11, pypdfium2 5.15.2, pytesseract 0.3.13, jiwer 4.0.0, semilla de escaneo 20261214.
