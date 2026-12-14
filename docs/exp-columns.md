# Experimento exp-columns: orden de lectura en columnas

Generado el 2026-12-14 con `python -m scripts.exp_columns`. **No editar a mano.** Las dos
salidas por página están en `data/processed/columns/` (fuera de git) para revisarlas a mano.

- **Por defecto:** `page.extract_text()` de pdfplumber, que lee cada línea de lado a lado de la página.
- **Por columnas:** franja del encabezado de página y luego cada columna recortada por su bbox (`src/columns.py`);
  los canales son franjas verticales de 8 pt o más sin palabras en el cuerpo.

| Página | Columnas detectadas |
|---|---|
| #3 p. 1 | 2 |
| #3 p. 2 | 2 |
| #3 p. 3 | 2 |
| #3 p. 4 | 2 |
| #4 p. 3 | 2 |

## Continuidad en el #3 frente al texto de una columna del #1

% de las secuencias de 6 palabras del #1 (D. Leg. 1269, versión SUNAT) que aparecen seguidas en la
extracción del #3 (todas sus páginas). El #1 es el texto consolidado de 2023: ningún método llega a 100 %.

| Extracción del #3 | Continuidad |
|---|---|
| Por defecto | 46,5 % |
| Por columnas | 90,3 % |
