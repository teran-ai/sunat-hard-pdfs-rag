# Plan del export para la web (aprobado)

Escrito y aprobado por Carlos el 2026-12-18, con la opción C. `scripts/export_web.py` escribe `web/data/*.json`, como `export_demo.py` en el proyecto 1. El sitio (Next.js) es otra tarea. Rama `web/export`, sacada de `eval/demo-set` (que contiene `main`).

## 1. De dónde salen las respuestas
- **Recomiendo exportar directo lo calificado**, sin Ollama: dev-set de `2026-12-17_1210_definition-terms`, demo de `2026-12-18_0926_demo`.
- **Por qué:** el veredicto es de ese texto exacto. El set de demo es de corrida única: regenerar sería repetirla, y cada respuesta distinta quedaría sin calificar.
- **Detalle:** el Excel no trae `chunk_id`; sale del `.jsonl` de la misma corrida (local, sin versionar). Hoy el texto coincide en 18 de 18 y 22 de 22; si una fila no coincide o cambia el sha256 de los chunks, el export falla.
- **Límite:** solo se puede exportar en esta máquina. Lo versionado es el resultado, `web/data/`.

## 2. Esquema
- **meta.json:** fecha, commit, modelos y revisiones, configuración, sha256 de chunks, prompt y sets, corridas de origen; corpus (#, título, URL oficial, páginas, escaneado, columnas).
- **questions.json (40):** `set` (`dev` | `demo`), `id`, `key` (`demo-11`), `type`, `question`, `expected_answer`, `expected_sources`, `evidence`, `answer`, `coverage`, `citations` [cita, `chunk_id`, URL con `#page=`], `retrieved` [puesto, `chunk_id`, puntuación, citado, extra], `checks`, `verdict`, `citation_error` (null en el dev-set: no se midió), `note`, `layer`, tiempos.
- **`note` y `layer`:** de un archivo nuevo, `eval/public-notes.csv` (`set;id;note;layer`), que redacto yo y apruebas tú. La «Nota» del Excel nunca se copia: tiene apuntes internos. Sin fila en el CSV, no hay nota.
- **Capas por confirmar (dev-set):** Q7 y Q13 generación, Q11 extracción (bitácora). Propongo recuperación para Q2, Q8 y Q16. Carlos ve la evidencia de cada una antes de escribirlas.
- **chunks.json:** `chunk_id`, documento, cita, ruta, páginas, tipo, si es OCR, URL; texto según la decisión del punto 4.
- **evaluation.json:** `dev` (18: 12 · 3 · 3), `demo` (22: 17 · 1 · 4) y `blind` (15: 9 · 4 · 2), sin ningún total sumado. Cada uno con su tabla por tipo y su advertencia. Del ciego, solo cifras fijas y la frase sobre B3 del README, tal cual: ni preguntas ni respuestas.
- **experiments.json:** de `eval/experiments.csv`, con cambio, métrica antes y después, decisión, causa y el título de su entrada en la bitácora (el export falla si no existe).
  - **Adoptados:** top-10 con `num_ctx` 12288, `above_far`, búsqueda exacta, enmascarado, title-fix, cálculo por código (1 y 2a), table-notes, definition-terms.
  - **Descartados:** RRF, reescritura de la pregunta (3 variantes), reglas 3 y 7 (juntas y por separado), enriquecimiento, OCR 2x y `--psm`, Otsu y quitar el fondo gris.

## 3. Página «PDF difíciles»: `hard-pdfs.json`
- **OCR de números (#2):** recall 74,0 % → 97,6 %, con un CER de solo 0,4 %. En un escaneado no visto (#1): 93,5 % → 97,1 %, con 1 reemplazo falso.
- **Columnas (#3, fixture que no se indexa):** continuidad 46,5 % → 90,3 %.
- **Tablas:** 3 tablas sin contexto lo ganan con `above_far`; la Q5 pasa de ❌ a ✅.
- **Notas en celdas:** 7 llamadas pegadas en 6 tablas, una alteraba un número de ley; corregidas. El puntaje bajó (12 · 3 · 3 → 12 · 2 · 4) y se adoptó igual, por ser correcto.
- **Definiciones en dos columnas:** 2 fragmentos corregidos; la subida de la Q16 no es mérito del arreglo.
- **Caso estrella, la Q11 de los dos sets:** el OCR perdió la cabecera de dígitos del #5 (recall 92,3 %, sin mejora). En el dev-set el sistema se abstiene; en el demo da un día equivocado con su cita. Mismo defecto, y el segundo fallo es peor. Muestra la fila original y la leída.

## 4. ¿Se publica el texto de los fragmentos? Carlos eligió la C
Son 161 de 297 fragmentos, el 56 % del texto del corpus: 39 de normas y 122 de guías.
- **A. Texto completo.** A favor: se ve qué leyó el modelo y por qué falló, como en el proyecto 1. En contra: republica media guía; hay que ampliar más `CLAUDE.md`; y las guías traen ejemplos con nombres de personas (4 fragmentos llevan enmascarado; el resto habría que revisarlo).
- **B. Solo cita, página y enlace al PDF.** A favor: cero extractos y siempre la versión oficial. En contra: no se ven los errores de extracción, que son el tema del proyecto, y los enlaces de SUNAT pueden cambiar.
- **C. Intermedia, la elegida.** Normas completas (el #5 del caso estrella se ve entero); de las guías, hasta 300 caracteres y el enlace. Si el fragmento contiene la evidencia de la fila, el extracto se centra en ella; si no, va desde el inicio.
- **Derechos:** no encontré avisos que prohíban reproducir en la capa de texto de los PDF (no miré las imágenes). Las normas suelen estar fuera del derecho de autor; las guías no lo doy por seguro.
- **En los tres casos** `CLAUDE.md` necesita una excepción para `web/data/` (respuestas y evidencia), en su propio commit.

## 5. Chequeos
- **`find_leaks`:** ningún texto del set ciego (preguntas, respuestas esperadas, evidencia, notas y respuestas del LLM) en `web/data/`. Ignora mayúsculas, tildes y espacios, y lo que ya es público. Si falla, muestra archivo e id, nunca el texto. Si falta el set ciego, `--check` falla en vez de aprobar.
- **`--check`, sin Ollama:** fugas, totales iguales a los Excel, 40 preguntas, todo `chunk_id` resuelto, experimentos anclados, datos personales (`src/pii.py`) en todo el texto publicado y límite de extracto.
- **Tests:** esquema, totales, nota solo desde el CSV, extractos, texto distinto entre Excel y `.jsonl`, y una fuga inventada que debe detectarse.
- **Commits:** plan y título del plan de demo; `CLAUDE.md`; notas públicas; experimentos; script con tests; `web/data/`.
