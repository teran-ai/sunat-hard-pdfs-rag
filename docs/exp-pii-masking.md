# Diseño: enmascarado de datos personales en la ingesta (implementado; ampliado el 2026-12-17)

Escrito el 2026-12-16, después de la alerta de datos personales (`docs/bitacora.md`, 16/12 (9)). Implementado ese
mismo día en `src/pii.py` (bitácora 16/12 (14)). Este documento no reproduce ningún dato: solo dice dónde están.

## Qué hay

| Documento | Página | Dato | Chunk hoy |
|---|---|---|---|
| Cartilla Renta 3.ª categoría 2025 (#7) | 28 | nombre completo de una persona natural (4 palabras) y su RUC 10 (contiene su DNI) | `cartilla-2025-0062` |
| Caso práctico RMT (#8) | 2 | nombre completo de un gerente general (3 palabras) y su DNI | `caso-rmt-0002` |

Medido sobre el texto de los 8 PDF (`pdfplumber`):

- cada nombre aparece una sola vez, y cada palabra del nombre aparece una sola vez en su página. Tres palabras del
  primer nombre aparecen además en otras páginas de la Cartilla (15, 17 y 27), en otro contexto: por eso la lista va
  por página y no por palabra;
- hay 1 DNI con etiqueta («DNI N°») y 1 RUC 10 en todo el corpus. El único número suelto de 8 dígitos es ese mismo
  DNI, que en el PDF queda en la línea siguiente a la etiqueta y en el chunk se une con ella;
- los datos están solo en el campo `text` de los 2 chunks, no en `route`, `unit`, `context` ni `table_rows`;
- el RUC 20 de las empresas de los ejemplos no es dato de una persona natural y no se toca.

## Dónde se enmascara

En `chunk_document` (`src/chunker.py`), dentro de `emit()`, antes de contar los tokens. Es el único punto por el que
pasa todo lo que se indexa:

- se aplica a `text`, `context` y `table_rows`, y por seguridad también a `route` y `unit`;
- se hace sobre el texto ya unido del chunk, no línea por línea, porque el DNI y su etiqueta están en líneas
  distintas del PDF;
- `n_tokens` se calcula después de enmascarar. Los marcadores son más cortos que lo que reemplazan, así que ningún
  chunk crece; el chequeo de 600 tokens de `report_chunks` lo confirma igual.

Nuevo módulo `src/pii.py` con una función pura `mask(text, doc_id, pages) -> str` y sus tests.

## Cómo se detecta (sin heurísticas)

| Dato | Detección | Reemplazo |
|---|---|---|
| DNI | regex con etiqueta: `\bDNI\b\s*(?:N\s*[°º.o]+)?\s*:?\s*\d{8}\b` (se conserva la etiqueta) | `DNI N° [DNI]` |
| RUC 10 | regex `\b10\d{9}\b` (el RUC 10 completo, que contiene el DNI) | `[RUC 10]` |
| Nombres | lista explícita por (documento, página) | `[NOMBRE]` |

- **No** se enmascaran números sueltos de 8 dígitos: sería una heurística, y en el corpus el único que hay es el DNI
  que ya detecta la regex con etiqueta.
- **La lista de nombres no guarda los nombres.** Guarda, por (documento, página), el número de palabras y el sha256 del
  nombre normalizado (NFC, minúsculas, espacios simples). `mask` calcula el hash de cada secuencia de n palabras del
  chunk, solo si el chunk cubre esa página, y reemplaza las que coinciden. Así la lista se versiona, la ingesta es
  reproducible y el repo no contiene ningún nombre.

```python
NAMES = {  # (doc_id, page): [(n_words, sha256 of the normalized name)]
    ("cartilla-2025", 28): [(4, "<sha256>")],
    ("caso-rmt", 2): [(3, "<sha256>")],
}
```

## Comprobaciones

- **Tests de `mask`**, con nombres y números inventados, nunca con los reales:
  - el DNI con y sin «N°» y con salto de línea;
  - el RUC 10 y que el RUC 20 no se toque;
  - el nombre en su página y el mismo nombre en otra página (no se toca);
  - un nombre partido entre dos líneas;
  - que el texto sin datos quede igual.
- **Nuevo chequeo en `report_chunks`:** cuenta lo que queda de DNI con etiqueta, de RUC 10 y de los hashes de la
  lista en todos los chunks. Si queda alguno, sale con exit 1.
- **Una auditoría como la del 16/12 (9)**, sobre `data/processed/chunks.jsonl` y sobre el índice, debe dar 0.

## Qué cambia

- **Solo 2 chunks:** `cartilla-2025-0062` y `caso-rmt-0002`. Cambian su `text` y su `n_tokens`; el resto queda idéntico,
  byte a byte.
- **Los ids no cambian:** enmascarar no parte ni une chunks, así que el total sigue en 297 y las fuentes del dev-set
  se resuelven igual.
- **Hay que reindexar:** `python -m scripts.chunk` y después `python -m src.index`. El índice se reconstruye entero,
  aunque solo cambian 2 vectores.

## Efecto en la evaluación

- Ninguna fuente esperada del dev-set ni del set ciego está en esas 2 páginas. **Efecto esperado: ninguno.**
- **Corrección (16/12 (14)):** se había escrito que ninguna corrida llevó esos chunks al contexto. Era falso:
  `caso-rmt-0002` estuvo en el contexto de Q4 a Q7 en 7 de las 8 corridas. La búsqueda se hizo por texto en
  `eval/runs`, pero esos jsonl guardan ids, no textos. El LLM local recibió los datos, aunque ninguna respuesta
  guardada los reproduce.
- **Riesgo de ruido:** con HNSW, reconstruir el índice puede cambiar algún candidato límite (Q10, Q13; bitácora 16/12
  (8)). Por eso conviene implementarlo después de la búsqueda densa exacta. Con ella, el criterio es exacto: el
  contexto debe ser idéntico en 18 de 18 preguntas.
- **Verificación:** una corrida `--label pii-masked --compare` contra la referencia vigente. Con `show_changed`, las
  filas que cambien deben ser 0. Si alguna cambia, se busca la causa antes de adoptar.
- **El meta de cada corrida ya registra el sha256 de `chunks.jsonl`**, así que queda constancia de qué corridas se
  hicieron con los datos enmascarados.

## Ampliación del 2026-12-17: nombres en tablas, por estructura

La auditoría del 16/12 buscó casos conocidos y no vio una segunda planilla de movilidad con nombres de trabajadores
(Caso práctico #8, p. 4). Desde el 17/12 los nombres en tablas se detectan por la estructura de la tabla, sin lista
(`src/pii.py`, `mask_table`; bitácora 17/12 (5)).

| Dato | Detección | Reemplazo |
|---|---|---|
| Nombres en una tabla | columna cuyo encabezado (primera fila, como en `src/tables.to_markdown`) contiene «nombres y apellidos» o «apellidos y nombres» | `[NOMBRE]` en cada celda de esa columna |

- **No se tocan:** las filas de resumen (TOTAL, TOTALES, SUBTOTAL), las celdas vacías, «razón social» (empresas, como
  el RUC 20) ni un formulario etiqueta-valor de 2 columnas («Apellidos y nombres | valor»), cuyo valor va al lado y
  no debajo.
- **Dónde:** en `emit()`, después de `mask`. Se reemplaza en `table_rows` y en el texto, solo celdas markdown
  completas (`| valor |`): las mismas palabras fuera de la tabla no cambian. Una tabla partida lleva todas sus filas
  en `table_rows`, así que cada parte enmascara los nombres que muestra. Si queda una celda sin reemplazar en el
  texto, la ingesta falla.
- **Un solo marcador `[NOMBRE]`**, sin numerar: ninguna pregunta del dev-set necesita distinguir trabajadores.
- **Comprobaciones:** tests con datos inventados (tabla con totales, singular y mayúsculas, tabla partida, razón
  social, formulario, tabla sin columna de nombres); `report_chunks` falla si una columna de nombres conserva un
  nombre; auditoría directa: 0 de 24 nombres en `chunks.jsonl` y en el índice.
- **Qué cambió:** 3 chunks (`cartilla-2025-0059`, `cartilla-2025-0060`, `caso-rmt-0006`), con los mismos ids.
  Corrida `mask-p27`: 0 de 18 respuestas cambian.
- **La lista con hash se mantiene** para los nombres sueltos en el texto (Cartilla p. 28 y Caso práctico p. 2).
