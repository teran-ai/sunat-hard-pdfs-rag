# Bitácora por día

Qué se hizo, qué se decidió y qué quedó pendiente cada día de trabajo.

## Lunes 14/12 · Corpus e ingesta (fase 1)

- **Corpus:** tema RMT, 7 documentos indexables congelados "vigentes al 14/12/2026" (`docs/corpus.md`, PR #1).
- **Ingesta, rama `feat/ingestion`:** entorno Python 3.14 con dependencias fijadas y estructura `src/ scripts/ tests/`.
- **Descarga:** 8 PDF oficiales con SHA-256 fijado en `src/corpus.py`; 8/8 coinciden.
- **Escaneados #2 y #5:** 200 dpi, ruido, rotación ±0,8°, semilla 20261214; dos corridas dan píxeles idénticos.
- **OCR (Tesseract 5.4, spa):** #2 CER 0,4 % pero recall de números 74 %: lee `°` como `9` ("art. 85°" → "859"),
  30 de 32 pérdidas. #5 (tabla): CER 10,1 %, WER 26,8 %, recall 84,6 %; pierde dígitos sueltos del encabezado del RUC.
- **Lección:** el CER bajo esconde números de artículo corruptos; el recall de números es la cifra que importa aquí.
- **Pendiente:** el reporte no mide el orden de lectura en columnas (#3, #4); decidir cómo tratar `°` antes del chunking.

## Lunes 14/12 (tarde) · exp-ocr, rama `exp/ocr-fixes`

- **Métrica corregida:** un decimal del OCR ("0,1") cuenta solo si el original lo tiene. Recall #5: 84,6 % → 92,3 %;
  #2 sigue en 74,0 %. Los 8 que faltan en #5 son encabezados del RUC que Tesseract no lee.
- **exp-ocr** (`docs/exp-ocr.md`, una corrida): a) 2x empeora (#5 81,7 %, el doble de tiempo); b) psm 4/6 no cambia
  #2 y baja #5 a 91,3 / 90,4 %; c) corrección de `9`/`%` tras "artículo": #2 74,0 % → **94,3 %**, 0 cambios en los
  originales de #2 y #5. Riesgo: cambia "artículo 119." en el original de #1.
- **Decisión pendiente (usuario):** nada adoptado; todo sigue apagado en `src/config.py`.
- **Tablas:** CSV de pdfplumber en `data/processed/tables/` para revisar a mano; #6 p. 14 da 0 tablas (es una lista).

## Lunes 14/12 (cierre) · Decisión sobre exp-ocr

- **Adoptada c)** como default (`OCR_FIX_DEGREE = True`), solo sobre texto que pasó por OCR, nunca sobre capa
  digital (test en `tests/test_extract.py`). Recall de números #2: **74,0 % sin corrección → 94,3 % con
  corrección**; #5 sin cambio (92,3 %). El reporte muestra ambas cifras.
- **Riesgo de sobreajuste:** la regla se ajustó sobre los errores del mismo #2 con que se mide; falta confirmarla
  en un documento no visto. **Caso conocido:** "artículo 119." sin ° (original del #1) se rompería si pasara por OCR.
- **Descartadas:** a) imagen 2x: #2 73,2 %, #5 81,7 %, ~2x tiempo; b) psm 4: 74,0 / 91,3 %; psm 6: 74,0 / 90,4 %.

## Lunes 14/12 (noche) · exp-ocr-round2 y columnas, rama `exp/ocr-round2`

- **#5, encabezados del RUC:** quitar el fondo gris (> 150 → blanco) recupera 2 de 8 ("6 y 7"), recall 92,3 % →
  94,2 %, pero el #2 de control baja 94,3 % → 93,5 % (pierde un 85 y un 119). Otsu: 0 de 8, baja ambos. Nada adoptado.
- **Validación del ° en un escaneado no visto (#1, misma receta y semilla, no se indexa):** recall 93,5 % sin
  corrección → 96,4 % con corrección; 17 reemplazos: 16 correctos, **1 falso** ("artículo 119."). Regla sin ajustar.
- **Columnas (#3, #4 p. 3):** recortar por columna (bbox) sube la continuidad del #3 frente al #1 de 46,5 % a
  **90,3 %**; en el #4 el art. 5 y su cronograma salen enteros (por defecto se intercalan con otra norma). Defecto:
  una celda de dos líneas se parte alrededor de la fecha. Nada adoptado.

## Lunes 14/12 (cierre 2) · Decisiones de exp-ocr-round2 y columnas

- **Adoptada:** extracción por columnas con `layout="columns"` por documento (#3 y #4) en `src/corpus.py`, sin
  autodetección (test). Continuidad del #3: 46,5 % → 90,3 %.
- **Descartados:** Otsu (#5 89,4 %, #2 92,7 %, 0 de 8 encabezados) y quitar fondo gris (#5 94,2 %, 2 de 8, pero #2
  baja a 93,5 %). Los 8 encabezados del #5 quedan como limitación conocida.
- **° validado en el #1 escaneado:** 93,5 % → 96,4 %, 16 reemplazos correctos y 1 falso (art. 119). En el reporte.
- **Defecto conocido:** celda "Buenos Contribuyentes… RUC" del #4 p. 3 partida alrededor de la fecha; sin corregir.
- **Revisión de tablas:** `data/processed/tables/revision-tablas.xlsx` (6 tablas + cronograma del #4 por columnas).

## Lunes 14/12 (noche 2) · Revisión manual de tablas

- `revision-tablas.xlsx`: las 6 tablas de pdfplumber (`find_tables`, configuración por defecto) tienen datos correctos ✅.
- 4_p3_a y 4_p3_b: ⚠️ por falta de contexto. Son dos cronogramas con encabezados idénticos; a quién aplica cada uno
  está en el párrafo de arriba, no en la tabla. La tabla sola no basta como fragmento.
- #4 p. 3 leído por columnas como texto: ⚠️ (encabezado y última fila partidos). Como tabla sale ✅.
- **Regla adoptada:** en páginas a columnas, el texto se lee por columnas y las tablas se extraen aparte con
  `find_tables` y se quitan del flujo de texto, para que no salgan duplicadas ni rotas.
- Siguiente: plan de chunking con tablas (pendiente de aprobar).

## Lunes 14/12 (noche 3) · Chunking con tablas (feat/chunking)

- 294 fragmentos: 196 de texto y 98 de tabla, todos ≤ 600 tokens (`bge-m3`, solo `tokenizers`). 81 pasan de 512, el límite habitual de un reranker.
- Cada tabla es un fragmento con su ruta en el encabezado. Origen del contexto: 17 `in_table`, 50 `above`, 19 `none`.
- Chequeos de `report_chunks` en verde: 0 filas de tabla en el texto, #2 escaneado con 16/16 unidades del original, 5/5 preguntas en borrador con la respuesta en un fragmento.
- Arreglos con datos:
  - #4 p. 1: un aviso a todo el ancho tapaba el canal → región propia, descartada.
  - #7: subtítulos en mayúsculas sin negrita → estilo "caps".
  - #6: la 1.2 absorbía la 2.1 con sus tablas → no se fusiona entre secciones distintas (cambio respecto de la base).
- **Pendiente:** el #6 p. 7, 9 y 10 pasa por OCR (imagen > 50 %, decisión 4), que reemplaza su capa de texto; los títulos del #2 escaneado quedan cortados en la primera línea.
- **Revisión:** `data/processed/chunks/revision-chunks.xlsx`.

## Lunes 14/12 (noche 4) · OCR solo sin capa de texto y títulos completos

- **#6 p. 7, 9 y 10:** se usa su capa de texto; el OCR queda solo para escaneados y páginas sin texto. Los pantallazos de la web de SUNAT no se indexan.
  - Caracteres por página, capa de texto frente a OCR: p. 7 139 / 1104, p. 9 393 / 1420, p. 10 338 / 1350.
  - El reporte de extracción conserva sus propios disparadores.
- **Títulos de artículo partidos:** una línea de título que termina en artículo, preposición o conjunción en minúscula, o en guion, sigue en la siguiente (máximo 5 líneas). Es una regla general, sin casos fijos, y tiene test.
  - Cambian 4 de las 16 unidades del #2 y ninguna de los documentos digitales.
  - La PRIMERA transitoria del #2 queda sin su última línea, porque la línea anterior termina en un año.
- 292 fragmentos (194 de texto, 98 de tabla); `report_chunks` en verde.

## Martes 15/12 · Títulos de las guías partidos en dos estilos y muestra de revisión

- **Detección:** Carlos vio rutas cortadas revisando fragmentos a mano, no por una métrica. En el #7, el título seguía en la línea siguiente en otro estilo (paréntesis abierto, o ítem en negrita que sigue en redonda) y quedaba como cuerpo.
- **Regla (solo guías, con test):** el título sigue mientras tenga un paréntesis abierto, termine en palabra abierta o no termine en puntuación y la línea siguiente empiece en minúscula. Un ítem de lista («a)», «b.») nunca se une. Máximo 2 líneas.
  - Cambian 18 de las 45 unidades del #7; 0 en las normas (#1, #2, #4), en el #5 y en las otras guías (#6, #8). 295 fragmentos; `report_chunks` en verde.
- **Limitaciones conocidas:** cartilla-2025-0027 y 0029 siguen incompletos. Subir el tope a 3 líneas no cambia nada: en uno, la «c)» de un inciso cierra el paréntesis; en el otro, la última línea es 1 pt menor. El paréntesis que va bajo el título 9 del #7 queda como cuerpo; no se crea una regla específica, porque sería sobreajuste.
- **Muestra** (`revision-chunks-muestra.xlsx`, 40 filas): las tablas del #4 p. 3, 10 tablas al azar, 5 fragmentos del #2, 10 del resto y los sospechosos (< 50 tokens o comienzo en minúscula fuera de una lista). El criterio «termina a mitad de frase» se descartó: se revisaron los 29 y ninguno era un corte real.
- **Lección:** revisar a mano una muestra encuentra errores de sentido que las métricas de tamaño no ven. Lo encontrado se convierte después en una regla general con test.

## Martes 15/12 (2) · Notas al pie, ° del OCR y fragmentos mínimos (fix/footnotes-and-ocr)

- **Superíndices** (Carlos los encontró revisando la muestra a mano): pdfplumber pegaba la llamada a la palabra o al número anterior (una ley citada con su nota quedaba con otro número). Ahora la llamada se escribe `[^página.n]` (el #7 numera por página: `[^5.1]` y `[^4.1]` no se confunden) y cada nota, `[^página.n]: …`, en un párrafo propio después del último párrafo de su página, aunque ese párrafo siga en la página siguiente. Regla general con test: dígitos ≤ 80 % del tamaño de su línea y elevados. #7: 58 notas en 32 páginas, 80 fragmentos cambian; #6: 4; resto: 0.
- **Limitaciones conocidas:** «8590» del #2 (85°) sin corregir: no hay regla general. Las llamadas dentro de tablas no se marcan. Notas del #6: la de la p. 16 va en letra de cuerpo y no se detecta; desde la p. 17 sus llamadas están dentro de tablas. **Notas huérfanas:** una nota puede quedar en otro fragmento que su llamada, porque va con el párrafo que cierra su página (cartilla-2025-0006 lleva `[^4.1]`; 0105, `[^45.1]` y `[^45.2]`).
- **OCR del #2:** dos reglas generales más, el segundo número de una lista de artículos (si queda mayor que el primero) y «N9» + número → «N°». 0 cambios en los originales digitales. Recall de números: #2 94,3 % → 97,6 %; validación #1 96,4 % → 97,1 %.
- **Fragmentos < 30 tokens:** se unen al siguiente de su sección (o al anterior si son los últimos). Se unen 2 (notas «*» de tablas del #8); la portada del #8 queda sola en su sección. 293 fragmentos; `report_chunks` en verde.
- **Páginas por parte:** cada parte de una sección partida lleva las páginas de su propio texto, no las de toda la sección (84 de 108 partes estrechan su rango; los textos no cambian).
- **Revisión de la muestra:** rs281-a1-0003 ❌, limitación conocida del #5 (cronograma escaneado leído como texto).

## Martes 15/12 (3) · Rutas equivocadas: títulos no detectados y fusión de hermanas (fix/section-merge)

- **Conteo inicial:** 12 fragmentos de texto contenían una sección distinta de su ruta; 0 en las normas. #7 tenía 8, por títulos no detectados. #6 tenía 3 por fusión de hermanas y 1 más.
- **Regla B (títulos):** la negrita se mide hasta el primer «(», porque la referencia legal va en redonda. En el #7, el nivel sale de las partes del número (2.3 → 2, 2.3.2 → 3, ítems → 4). Un ítem de lista nunca es título. 11 títulos nuevos del #7, revisados uno a uno por Carlos; 26 unidades y 102 de 170 rutas del #7 cambian; 0 en los demás documentos.
- **Regla A (fusión):** al unir dos hermanas cortas, la ruta es la del padre común; si el que absorbe es el padre, conserva la suya. El título absorbido queda como línea dentro del fragmento. Cambian 3 rutas del #6 y 4 del #7 (2.3.2 + 2.3.3 → 2.3); los textos no cambian.
- **Conteo final: 1.** Es «1. Canal Web» del #6: un ítem de lista en negrita con letra de cuerpo, dentro de la 2.4. No es un título, así que no se crea regla.
- 297 fragmentos; `report_chunks` en verde; suite completa: 116 tests.

## Martes 15/12/2026 · Set de desarrollo congelado (eval/dev-set)

- `eval/dev-set.xlsx` tiene 18 preguntas con las columnas del set de peru-university-regulations-rag, más `evidence`: cita de máx. 2 líneas, con doc y página.
- Tipos: 5 `guide`, 2 `norm`, 2 `table`, 1 `table_ocr_expected_fail` (Q11), 1 `calc`, 2 `cross_doc`, 1 `false_premise`, 1 `partial`, 3 `out_of_scope`.
- Carlos verificó Q10 y Q11 contra los PDF originales. Q11 debe fallar: el OCR perdió la cabecera de dígitos de la tabla del #5.
- **Congelado el 15/12/2026:** las 18 filas pasan a CONGELADO y el set no se modifica durante los experimentos.
- Pendiente: un set ciego de 5-6 preguntas, escrito aparte más adelante.

## Martes 15/12/2026 (2) · Línea base: indexado, recuperación y una corrida del set (feat/baseline)

- **Config (la final del proyecto anterior, sin cambios):** `BAAI/bge-m3` @5617a9f61b en Chroma, coseno, y `bge-reranker-v2-m3` @953dc6f6f8 (`max_length` 512, fp16). 50 candidatos → top-8 con máx. 4 por documento, + hasta 2 extra con tope 6. Multi-query apagada.
- **LLM y prompt:** `gemma4:26b` en Ollama (temp. 0, seed 42, `num_ctx` 8192, sin thinking). Prompt `answer_es.txt` (sha256 da35794d38ff): reglas 1-6 y 10-11 del original palabra por palabra; fuera las 7-9.
- **Versiones:** torch 2.15.0+cu134, sentence-transformers 6.3.0, transformers 5.26.0, chromadb 1.5.9 y tokenizers 0.23.3. Commit 7111695; chunks sha256 d7d23a00c5a1. Índice: 297 chunks (198 texto, 99 tabla).
- **Reranker y longitud:** 82 de los 297 chunks pasan de 512 tokens y el reranker los trunca: 66 de 198 de texto (57 del #7) y 16 de 99 tablas (8 del #8). Es una posible causa de fallos del reranker; no se cambia en la línea base.
- **Corrida única de las 18 preguntas:** 92 s. Prompt máx. 6 426 tokens (78 % de `num_ctx`; parada al 90 %).
- **Chequeos automáticos:** 13 de 18 preguntas fallan algún chequeo; `retrieval_recall` medio 0,47 y `citation_recall` 0,33; cobertura como se esperaba en 13 de 18. Son ayuda, no veredicto: falta la calificación manual en `eval/results/2026-12-15_baseline.xlsx`.
- La fuente esperada por página («Carpeta RMT p. 3») acepta cualquier chunk de esa página: el `retrieval_recall` es laxo en las guías.

## Martes 15/12/2026 (3) · Calificación manual de la línea base

- **Cifra base: ✅ 8 · ⚠️ 4 · ❌ 6 de 18.** Calificación de Carlos en `eval/results/2026-12-15_baseline.xlsx`.
- **No recuperó la fuente esperada: Q2, Q4, Q5, Q13 y Q16.** En la Q4 citó en su lugar la tabla de tasas de la Cartilla p. 63. La Q13 estaba en la lista de «no cubren» con fuentes recuperadas, pero no llegó el D. Leg. 1269 art. 7 (retrieval 0).
- **«No cubren» por error con la fuente recuperada: Q7.** La Q13 también respondió «no cubren», pero sin fuente.
- **Cronograma equivocado citando la Cartilla p. 6: Q5, Q6 y Q11.** La Q5 da la fecha de los no MYPE, la Q6 no precisa el dígito 3 y la Q11 responde fechas de la declaración anual a una pregunta sobre la mensual.
- **Lección para el set ciego:** la Q6 («no soy MYPE») es ambigua, porque la Ley 31940 también cubre a las personas naturales. Las preguntas ciegas deben fijar el sujeto sin dejar otra lectura.

## Martes 15/12/2026 (4) · Diagnóstico de recuperación de la línea base (exp/retrieval-diagnosis)

- `scripts.diagnose_retrieval`, sin cambiar la config, mide 19 fuentes esperadas de 15 preguntas. Llegan al LLM 7 fuentes (7 preguntas, todas en el top-8 y ninguna como extra).
- **Pérdidas por etapa:** búsqueda densa 0 (todas entran en el top-50), reranker 12 fuentes (8 preguntas: Q2, Q4, Q5, Q6, Q8, Q12, Q13, Q16), tope por documento 0. Coincide con los fallos de recuperación de la corrida base.
- **El reranker baja lo que la búsqueda densa traía arriba:** Q4 1→9, Q12 5→9, Q2 (art. 6) 8→13, Q16 42→37 y 21→38. Sube algunos sin llegar al top-8: Q5 25→12, Q6 15→10, Q13 23→10.
- **Más de 512 tokens:** ninguna de las 12 fuentes perdidas lo supera. El único chunk esperado que lo supera es el de la Q10 (557), y llega en 4.º lugar, así que el truncado no explica estos fallos.
- **Top-8 en las preguntas perdidas:** la Cartilla (#7) ocupa 3 o 4 puestos en 5 de las 8 (Q4, Q5, Q6, Q13, Q16); el D. Leg. 1269 llena su tope de 4 en la Q12.

## Martes 15/12/2026 (5) · Variantes de recuperación simuladas, sin LLM (exp/rerank-variants)

- `scripts.simulate_retrieval` reutiliza los rankings denso y del reranker; todas las variantes conservan los 2 extras de la base. Tokens del prompt ≈ 107 + 1,056 · tokens bge-m3, ajustado sobre la corrida base (error máx. 6 %).
- **Base (top-8, tope 4):** 7/19 fuentes y 7/15 preguntas; prompt máx. 6 441 tokens (79 % de 8 192).
- **top-10 y top-12 (tope 4):** 11/19 y 10/15. Ganan Q6, Q12 y Q13; prompt máx. 7 338 (90 %) y 7 846 (96 %). top-12 no gana nada sobre top-10.
- **RRF denso+reranker (k=60):** top-8 da 10/19 y 9/15 (ganan Q12 y Q13; 5 816 tokens, 71 %); top-10 da 11/19 y 9/15 (6 634, 81 %).
- **Tope 3, top-8:** 9/19 y 8/15 (gana Q12; 6 035, 74 %). **Sin reranker (solo denso), top-8:** 10/19 y 8/15 (gana Q12; 5 488, 67 %).
- Ninguna variante pierde preguntas frente a la base. Q2, Q4, Q5, Q8 y Q16 no llegan en ninguna.
- top-10 y top-12 rozan el tope de parada del 90 % de `num_ctx`, y la estimación tiene ±6 %. No se cambia la config por defecto.

## Martes 15/12/2026 (6) · Corridas A y B con LLM (exp/rerank-variants)

- **Prueba de VRAM:** `num_ctx` 12288 queda 100 % en GPU, con 23,8 de 24,5 GB, igual que con 8192. Un prompt de 7 417 tokens tarda 4,0 s, frente a 3,4 s para uno de 4 925 con 8192.
- **Código:** `eval.run --top-k --num-ctx --ranking --base`. Los defaults no cambian. Con `--base` se marca «cambió vs base» y se copia el veredicto base en las filas iguales. Ambas corridas, commit 3c24ce1.
- **A · top-10, tope 4, `num_ctx` 12288:** 96,9 s; prompt máx. 7 293 tokens (59 %); `retrieval_recall` medio 0,70 (base 0,47). Cambian 9 de 18 respuestas: Q2, Q3, Q4, Q5, Q6, Q9, Q10, Q11, Q17.
- **B · RRF denso+reranker (k=60), top-8, `num_ctx` 8192:** 105,8 s; prompt máx. 5 861 (72 %); `retrieval_recall` 0,63. Cambian 11 de 18: Q1, Q3, Q4, Q5, Q6, Q8, Q9, Q10, Q11, Q12, Q17.
- Q12 y Q13 entran en el contexto de A, pero su respuesta no cambia, así que heredan su veredicto (✅ y ❌).
- **Ojo:** no hay medida de ruido. Un cambio de respuesta puede venir del contexto o de la variación del LLM. Falta la calificación de las filas cambiadas.

## Martes 15/12/2026 (7) · Piso de ruido: la base repetida una vez

- Repetí la base con la misma config (commit 5bab641): 86,2 s. **Cambian 0 de 18 respuestas**: todas heredan su veredicto.
- En una pregunta cambia el contexto: en la Q15 entra otro 8.º chunk, entre puntuaciones del reranker casi nulas (≈ 0,0001). La respuesta no cambia.
- Con esta config, el LLM no varía. Los cambios de A (9) y B (11) vienen del cambio de contexto o de `num_ctx`, no del azar.

## Martes 15/12/2026 (8) · Calificación de A y B, y decisión

| Corrida | ✅ | ⚠️ | ❌ | `retrieval_recall` | Prompt máx. | Tiempo |
|---|---|---|---|---|---|---|
| Base (top-8, `num_ctx` 8192) | 8 | 4 | 6 | 0,47 | 6 426 | 92,0 s |
| A · top-10, `num_ctx` 12288 | 10 | 2 | 6 | 0,70 | 7 293 | 96,9 s |
| B · RRF denso+reranker, top-8 | 10 | 1 | 7 | 0,63 | 5 861 | 105,8 s |

- **Frente a la base:** A mejora Q6 y Q9 (⚠️ → ✅) sin empeorar ninguna. B mejora las mismas, pero empeora la Q8 (⚠️ → ❌: no menciona 1 700 UIT ni el Régimen General). Piso de ruido: 0 respuestas cambian. Carlos corrigió A Q4 y B Q4, Q5 y Q8.
- **Decisión (Carlos): se adopta A como config por defecto**, con `TOP_K` 10 y `LLM_NUM_CTX` 12288 en `src/config.py`. B y RRF quedan descartados, con sus cifras; `--ranking rrf` se mantiene solo para reproducirlos.

## Martes 15/12/2026 (9) · Regla above_far y corrida (exp/schedule-tables)

- **Causa:** las dos tablas de la Cartilla p. 6 no tenían contexto, porque su párrafo de intro queda a 37 y 33 pt y el límite es 27,5. Son idénticas salvo las fechas.
- **Regla `above_far`:** si el párrafo de encima pasa del límite, se usa igual si está en la misma sección y no hay otra tabla ni título entre ambos. Pasan 3 tablas, todas del #7: p. 6 T1 y T2, y p. 45 T1. 0 cambios en tablas que ya tenían contexto y en chunks de texto. Índice reconstruido.
- **Corrida** (config A, commit 21bf8e6): 130,3 s, prompt máx. 7 293. Cambian 4 de 18 frente a A (Q1, Q5, Q6, Q11), todas con otro contexto. Las otras 14 heredan el veredicto de A.
- **Puestos tras el reranker (A → ahora):** Q5 Cartilla T1 8 → 5, T2 9 → 9; Q6 T1 4 → 3, T2 8 → 5; Q11 T1 3 → 5, T2 4 → 3. La R.S. 386 no cambia: sigue fuera en la Q5 y como extra #11 en la Q6.
- Q1 cambia de rebote: entra un chunk de la R.S. 386 y sale uno de la Carpeta. El tiempo sube por generación (~1,5 s más por pregunta, con prompts iguales), no por la regla.
- Falta calificar Q1, Q5, Q6 y Q11.

## Martes 15/12/2026 (10) · Calificación above_far y decisión

- **Calificación:** ✅ 11 · ⚠️ 2 · ❌ 5. A: 10 · 2 · 6; base: 8 · 4 · 6.
- **Q5 ❌ → ✅:** distingue la tabla general de la de la Ley 31940. Q1 y Q6 siguen ✅.
- **Q11 sigue ❌, pero es un fallo más seguro:** ya no da una fecha falsa de la Cartilla p. 6, sino que dice que las fuentes no lo cubren. La fila de enero del #5 (OCR) sigue sin llegar al contexto.
- **Decisión (Carlos): se adopta la regla `above_far`.** Queda en `src/tables.py` y `src/chunker.py`; los chunks y el índice ya están regenerados con ella.

## Miércoles 16/12/2026 · Diagnóstico de las 7 filas no correctas de above_far (feat/eval-diagnosis)

- `eval.run`: `--compare` (alias de `--base`), hora en el nombre (`<fecha>_<HHMM>_<etiqueta>`), config de chunking en `summary` y resumen por tipo en consola. Nuevo `docs/playbook.md` con el método de evaluación.
- **Por etapa** (`scripts.diagnose_retrieval`, config actual): todas las fuentes esperadas están entre los 50 candidatos densos; el reranker deja fuera 8 de 19 (5 preguntas).
- **Reranking (4):** Q2 (densa 8/21/28 → 13/24/34), Q4 (la UIT de la Cartilla p. 3: 11 → 16), Q8 (art. 9: 15 → 17), Q16 (21/42 → 37/38). Son preguntas en lenguaje de dueño de pyme; las simulaciones del 15/12 no recuperan ninguna con top-12, RRF, tope 3 ni solo densa.
- **Generación (2):** Q7 (art. 1 en el puesto 2) y Q13 (art. 7 en el puesto 10, con puntuaciones del reranker ≈ 0). Ambas responden «no cubren esta pregunta» pese a las reglas 4 y 7 del prompt.
- **Extracción (1):** Q11, fallo esperado: el OCR perdió la cabecera de dígitos del #5. Además, la fila de enero queda en el puesto 13 tras el reranker.
- **Próximo experimento propuesto (exp/query-rewrite):** activar la multi-query ya implementada (`QUERY_REWRITE`, 3 variantes, RRF), que ataca las 4 de reranking. Primero se mide solo la recuperación; la corrida con LLM se hace solo si mejora.
  - Riesgo: falló en los dos proyectos anteriores, y con variantes no se aplican los 2 chunks extra (hay que igualarlo antes de medir).
- **Criterio de adopción (escrito antes de ver resultados):** al menos 2 de Q2, Q4, Q8 y Q16 suben y ninguna ✅ baja; las `out_of_scope` (Q14, Q15, Q18) siguen ✅.
- **En cola:** el prompt para Q7 y Q13 (la abstención total como último recurso).

## Miércoles 16/12/2026 (2) · exp/query-rewrite, solo recuperación: descartado (feat/eval-diagnosis)

- **Montaje:** nuevo `prompts/rewrite_es.txt`, sin ejemplos del set; 3 variantes, temp. 0. La fusión ahora aplica a la lista RRF la misma `select` (tope 4 + 2 extras) que una sola pregunta; antes, con variantes, no había extras. `diagnose_retrieval --rewrite`.
- **Variantes:** traducen el vocabulario en Q4, Q8 y Q16; en la Q2 dicen «pagos a cuenta», pero no «tasa».
- **Fuentes en el contexto:** 11/19 → 15/19. Q4 y Q16 completas (UIT 16 → 4; art. 5 37 → 1; Carpeta p. 3 38 → 6). Q2, 2 de 3 (el art. 5 queda 11.º). Q8 sigue fuera (17 → 11).
- **Baja una ✅:** en la Q12, la Carpeta p. 15-16 pasa de 9 a 15 y sale del contexto. Las demás ✅ no pierden fuentes.
- **Criterio no cumplido** (2 de 4 suben, pero una ✅ baja). No se corre el LLM; `QUERY_REWRITE` sigue apagado.
- **Causa: la fusión, más una variante mala.** El RRF da el mismo peso a las 4 listas. Q12: puesto 9 en la original, 3 / 19 / fuera en las variantes (la 3.ª habla de «enajenación de rentas»). Q8: el reranker la pone 37 / 31 / 38 con las variantes, frente a 17 con la original.
- **Siguiente experimento propuesto:** enriquecer cada chunk con preguntas o palabras clave en lenguaje de pyme, escritas por el LLM local, para el índice denso y el reranker. Sin implementar.

## Miércoles 16/12/2026 (3) · exp/query-rewrite-weighted: descartado (feat/eval-diagnosis)

- **Un cambio:** en el RRF, la pregunta original pesa 2 y cada variante 1 (`REWRITE_ORIGINAL_WEIGHT`, que por defecto sigue en 1). Mismo prompt, mismas 3 variantes (idénticas a las de la corrida sin peso), misma selección. Test: con peso 1 el resultado es idéntico al de la fusión sin peso.
- **Fuentes en el contexto:** antes 11/19 · sin peso 15/19 · con peso 2 **16/19**. Con peso 2 entra además la Q8 (art. 9: 11 → 9). Mejoran 3 de 4 (Q4, Q8 y Q16 completas; Q2, 2 de 3).
- **Q12 (✅) sigue perdiendo su fuente:** Carpeta p. 15-16, 9 → 13 con peso 2 (15 sin peso). **Criterio no cumplido; no se corre el LLM.** El peso no se ajusta.
- **El rewrite sí resolvió el vocabulario:** sin peso, las fuentes pasan de 11 a 15 de 19. Se descarta por la fusión, que deja caer una fuente de una ✅, no por la traducción.
- **Q5 es ✅ aunque su fuente (R.S. 386 art. 5) se pierde en las tres configuraciones:** perder la fuente no implica una respuesta incorrecta. El criterio de recuperación es más estricto que el veredicto.
- **Ruido del reranker:** el puesto de la Q13 sin variantes pasa de 10 a 11 entre dos corridas de hoy (fp16 en GPU); su etapa no cambia.
- **Siguiente:** enriquecimiento de chunks, solo diseño, en `docs/exp-enrichment.md`. El prompt para Q7 y Q13 sigue en cola.

## Miércoles 16/12/2026 (4) · Cambio de criterio para query-rewrite-w2 (feat/eval-diagnosis)

- **Cambio de criterio:** el filtro de recuperación («ninguna ✅ pierde su fuente») resultó ser un proxy imperfecto (Q5 es ✅ con la fuente perdida).
- Para query-rewrite-w2, la decisión pasa a los veredictos: se adopta solo si al menos 2 de Q2, Q4, Q8 y Q16 mejoran en veredicto, ninguna ✅ empeora (Q12 incluida) y Q14, Q15 y Q18 siguen ✅.
- Cambio decidido después de ver la recuperación; se valida con el set ciego.

## Miércoles 16/12/2026 (5) · query-rewrite-w2 con LLM: calificación y descarte (feat/eval-diagnosis)

- **Corrida** (`--rewrite --original-weight 2`, commit c3a5461): 178,1 s; prompt máx. 5 963 tokens. Cambian 12 de 18 respuestas frente a above_far.
- **Calificación (Carlos):** ✅ 11 · ⚠️ 3 · ❌ 4 (above_far: 11 · 2 · 5). Mejoran Q2 (❌ → ⚠️), Q8 (⚠️ → ✅) y Q16 (❌ → ⚠️). Empeoran Q3 (✅ → ⚠️) y Q4 (⚠️ → ❌). Q14, Q15 y Q18 siguen ✅.
- **Descartado según el criterio:** la Q3 baja de ✅ a ⚠️, aunque mejoran 3 de 4. `QUERY_REWRITE` sigue apagado y `REWRITE_ORIGINAL_WEIGHT` sigue en 1.
- **Hallazgo:** la recuperación mejora. La Q12 se mantiene ✅ aunque pierde su fuente, lo que confirma que el filtro de recuperación era imperfecto. Pero la generación empeora con un contexto distinto: la Q3 omite el coeficiente y el 1,5 % teniéndolos en el contexto, y la Q4 se abstiene con el art. 5 y la UIT en el contexto.
- **Con Q7 y Q13 ya son 4 fallas de generación con el contexto correcto: ahora el cuello de botella es la generación.**
- **Plan:** rewrite-w2 queda apagado, pendiente de volver a probarse cuando se arregle la generación. El enriquecimiento de chunks queda en pausa. Siguiente: `exp/answer-prompt`.

## Miércoles 16/12/2026 (6) · exp/answer-prompt: criterio y reglas, antes de correr (feat/eval-diagnosis)

- **Un cambio:** solo las reglas 3 y 7 del prompt, en `prompts/answer_es_exp.txt` (`--prompt`). El default `answer_es.txt` no cambia. Se mide sobre above_far, sin rewrite.
- **Regla 3:** «Antes de decir que los documentos no cubren la pregunta, revisa si algún fragmento responde una parte de ella (aplica la regla 4) o permite corregir algo que la pregunta da por hecho (aplica la regla 7). Solo si no hay nada de eso, responde exactamente: Los documentos no cubren esta pregunta.»
- **Regla 7:** «Si la pregunta da por hecho un requisito, una condición o un dato que los fragmentos no establecen, o establecen de otra forma, dilo y responde con lo que los fragmentos sí establecen, citando.» Se quita el ejemplo de la norma derogada.
- **Criterio (escrito antes de correr):** al menos 2 de Q4, Q7 y Q13 mejoran en veredicto; ninguna ✅ empeora (Q3 incluida); Q14, Q15 y Q18 siguen ✅. Una ✅ que ahora termine con un «Los documentos no cubren:» innecesario cuenta como empeorar.
- **Idea en cola (sin diseñar):** que el cálculo de las preguntas tipo calc (Q4) lo haga el código, no el LLM.

## Miércoles 16/12/2026 (7) · exp/answer-prompt: calificación y descarte (feat/eval-diagnosis)

- **Corrida** (`--prompt prompts/answer_es_exp.txt`, commit 80b0289): 105,5 s; prompt máx. 7 347 tokens. Contexto idéntico a above_far en 18 de 18; cambian 12 de 18 respuestas.
- **Calificación (Carlos):** ✅ 11 · ⚠️ 3 · ❌ 4 (above_far: 11 · 2 · 5). Objetivo: Q7 ❌ → ⚠️ (desmiente la premisa, pero sin los 1 700 UIT ni cita); Q4 sigue ⚠️, pero peor (pierde el 29,5 % y la línea final no tiene el formato); Q13 sigue ❌. Ninguna ✅ empeora.
- **Descartado:** de las 3 objetivo solo mejora la Q7. El default sigue siendo `answer_es.txt`.
- **Q13 es un problema de contexto** (art. 7 en el puesto 10, con puntuación ≈ 0), no de reglas. **Q4 necesita el cálculo por código** (ya en cola).
- **Sensibilidad al prompt:** un cambio menor movió 12 de 18 respuestas. Ejemplo: la Q9 habla de «discrepancias» cuando las fuentes coinciden (regla 6 mal aplicada).
- **Idea en cola:** probar solo la regla 7 nueva.
- **Pausa de experimentos sobre el dev-set:** hoy van 3 experimentos con las mismas 18 preguntas. Antes de seguir ajustando hace falta el set ciego.

## Miércoles 16/12/2026 (8) · Ruido entre corridas: viene de HNSW, no del reranker (feat/eval-diagnosis)

- **Hipótesis (reranker distinto entre procesos): no confirmada.** Tres procesos separados (uno con el LLM antes, como `diagnose --rewrite`): con los mismos candidatos, las puntuaciones del reranker son idénticas (diferencia 0) y el top-12 no se mueve.
- **La fuente real es la búsqueda densa:** el vector de la pregunta es idéntico entre procesos (diferencia 0), pero Chroma devuelve otro top-50 en Q10 (desde el puesto 37) y en Q13 (desde el 49).
- **Frente a la búsqueda exacta** (coseno sobre los 297 embeddings guardados): un proceso coincide; el otro pierde 1 vecino exacto en Q10 y 1 en Q13. HNSW es aproximado (`ef_search` 100) y su resultado varía entre procesos.
- Explica la Q13 10 → 11 de hoy: entra o sale un candidato y se corre el orden. El piso de ruido del 15/12 (0 de 18 respuestas cambian) sigue valiendo, pero el contexto puede variar en algún candidato límite.
- **No se implementa la opción 3** (redondeo y desempate en el reranker): no ataca esta causa. **Propuesta, pendiente de aprobación:** búsqueda densa exacta (son 297 chunks) detrás de un flag apagado.

## Miércoles 16/12/2026 (9) · Alerta de datos personales: auditoría de lo versionado (feat/eval-diagnosis)

- **Hallazgo (al preparar el set ciego):** la Cartilla p. 28 trae el nombre y el RUC 10 de una persona natural (ese RUC contiene un DNI), y el Caso práctico p. 2, el nombre y el DNI de un gerente. Son ejemplos de guías oficiales; no se puede comprobar si son ficticios.
- **Auditoría (solo lectura):** se buscaron los nombres, los apellidos, el RUC 10, el DNI que contiene y cualquier RUC 10 en los 267 blobs del historial de git, con los xlsx leídos celda por celda (`eval/dev-set.xlsx` y `eval/results/*.xlsx` incluidos). **Sin coincidencias.** El control positivo (los mismos términos sobre el texto fuente) sí los encuentra.
- **PDF:** ninguno versionado, ni ahora ni en el historial; nada de `data/` entró nunca al historial.
- **En local (no versionado):** solo en 2 chunks, `cartilla-2025-0062` y `caso-rmt-0002`, y por tanto en el índice. Ninguna de las 7 corridas de `eval/runs` los llevó al contexto.
- **Set ciego:** ninguna pregunta depende de esas 2 páginas. Siguiente: diseño del enmascarado en la ingesta.

## Miércoles 16/12/2026 (10) · Alerta de datos personales: diseño del enmascarado (feat/eval-diagnosis)

- **Alerta:** hay datos personales en 2 chunks (Cartilla p. 28, Caso práctico p. 2), solo en local. Se diseña su enmascarado; no se implementa todavía. Diseño: `docs/exp-pii-masking.md`.
- **Detección sin heurísticas:** el DNI por regex con etiqueta y el RUC 10 completo por regex; los nombres, con una lista explícita por (documento, página) que guarda hashes, no nombres. Los números sueltos de 8 dígitos no se tocan.
- **Dónde:** en `emit()` de `chunk_document`, antes de contar tokens. Cambian solo esos 2 chunks; los ids y el total (297) se mantienen.
- **Reindexar:** sí (`scripts.chunk` y luego `src.index`). Efecto esperado en la evaluación: ninguno, porque ninguna fuente ni ninguna corrida usó esas páginas. Se implementa después de la búsqueda exacta, para poder exigir el mismo contexto en 18 de 18.
- **Playbook:** queda como paso estándar de la ingesta, en sus dos versiones.

## Miércoles 16/12/2026 (11) · Búsqueda densa exacta: medición en 3 procesos (feat/eval-diagnosis)

- **Implementada detrás de un flag** (`DENSE_SEARCH = "hnsw"`, `--dense exact`; commit 71ac821): coseno float64 sobre los 297 embeddings guardados, desempate por `chunk_id`. Test contra una búsqueda exacta de referencia.
- **3 procesos separados, 18 preguntas:** el top-50 exacto es idéntico en los 3 (ids, orden y puntuaciones bit a bit).
- **HNSW frente a la exacta:** esta vez difieren Q13, Q14 y Q15, no la Q10. Le faltan de 0 a 3 vecinos exactos según el proceso, y un proceso coincide en todo.
- **Contexto final (top-10 y extras tras el reranker):** cambia en 3 casos (Q13, Q14 y Q15, cada uno en un solo proceso). La Q14 pierde un candidato del puesto 6.
- **No se cumple la condición literal** («solo cambian Q10 y Q13»): las preguntas afectadas varían entre procesos, y el ruido de HNSW es mayor que el medido en (8). El default no cambia; la decisión queda para Carlos.

## Miércoles 16/12/2026 (12) · Búsqueda exacta como default: condición reformulada, antes de la corrida (feat/eval-diagnosis)

- **Condición reformulada (Carlos):** la condición escrita («solo cambian Q10 y Q13») buscaba asegurar que las diferencias vinieran solo de HNSW. Ese propósito se cumple: la búsqueda exacta es idéntica en 3 procesos, y cada diferencia es un vecino exacto que HNSW perdió. Lo que falló fue suponer que el ruido de HNSW estaba en Q10 y Q13; es mayor (Q13, Q14 y Q15 en la medición de (11)).
- **Decisión:** `DENSE_SEARCH = "exact"` pasa a ser el default. Nueva referencia: `--label above_far-exact --compare` contra above_far. Filas que se esperan cambiadas: Q13, Q14 y Q15; Carlos califica solo las que cambien.
- **Después:** el enmascarado de datos personales (`docs/exp-pii-masking.md`), verificado con el contexto idéntico al de above_far-exact en 18 de 18, sin otra corrida del LLM.

## Miércoles 16/12/2026 (13) · above_far-exact: nueva referencia (feat/eval-diagnosis)

- **Corrida** (`--label above_far-exact --compare` above_far, búsqueda exacta por default, commit 5f4e8e8): 118,2 s; prompt máx. 7 293 tokens.
- **0 de 18 respuestas cambian y el contexto es idéntico en 18 de 18** (comparado con los jsonl de las dos corridas). Se esperaban cambios en Q13, Q14 y Q15, pero en el proceso de above_far HNSW había coincidido con la búsqueda exacta.
- **Calificación:** los veredictos se copiaron de above_far, así que no hubo nada que calificar: ✅ 11 · ⚠️ 2 · ❌ 5, igual que above_far.
- **above_far-exact pasa a ser la referencia:** la misma calidad, sin el ruido de HNSW. Siguiente: el enmascarado de datos personales.

## Miércoles 16/12/2026 (14) · Enmascarado de datos personales: implementado y verificado (feat/eval-diagnosis)

- **Implementado** según `docs/exp-pii-masking.md` (commit 855bc2e): `src/pii.py` se aplica en `emit()`; `report_chunks` falla si queda algo. 9 tests, todos con datos inventados.
- **Chunks:** siguen siendo 297, con los mismos ids. Cambian solo `cartilla-2025-0062` (340 → 337 tokens) y `caso-rmt-0002`. Chequeo de `report_chunks`: 0 chunks con datos. Índice reconstruido: 0 de 297 documentos con datos.
- **Contexto idéntico al de above_far-exact en 18 de 18** (búsqueda sin LLM). No hace falta otra corrida.
- **Corrección de (9):** `caso-rmt-0002` estuvo en el contexto de Q4 a Q7 en 7 de las 8 corridas, above_far-exact incluida. Se buscó el texto en `eval/runs`, que guarda ids, no textos. El LLM es local y ninguna respuesta guardada (8 jsonl y 8 xlsx) reproduce los datos.
- **Consecuencia:** desde ahora el LLM recibe `[NOMBRE]` y `[DNI]` en ese chunk. Las respuestas de Q4 a Q7 podrían variar en la próxima corrida; si cambian, show_changed lo mostrará.

## Miércoles 16/12/2026 (15) · baseline-pii: nueva referencia (feat/eval-diagnosis)

- **Corrida** (`--label baseline-pii --compare` above_far-exact; búsqueda exacta y chunks enmascarados): 97,3 s; prompt máx. 7 293 tokens. Contexto idéntico en 18 de 18; cambian 3 de 18 respuestas (Q4, Q5 y Q6).
- **Calificación (Carlos):** Q4 ⚠️ (más pobre: omite el tramo del 29,5 %, el mismo patrón que en answer-prompt) · Q5 ✅ · Q6 ✅ (pierde el matiz «de corresponder», menor). Total ✅ 11 · ⚠️ 2 · ❌ 5, igual que above_far-exact.
- **Marcadores:** ninguna de las 18 respuestas reproduce `[NOMBRE]`, `[DNI]` ni `[RUC 10]`, ni menciona un DNI, un nombre o un gerente.
- **Q4 cambia solo con enmascarar un chunk del contexto:** es inestable ante cambios mínimos. Refuerza la prioridad del cálculo por código para las preguntas calc.
- **baseline-pii pasa a ser la referencia.**

## Miércoles 16/12/2026 (16) · Set ciego verificado; alerta de datos personales en la Cartilla p. 27 (feat/eval-diagnosis)

- **Set ciego verificado, 15 de 15, con 6 correcciones tras revisarlo contra los PDF.** Su único origen es `eval/blind-set.xlsx`, sin versionar.
- **Alerta:** la tabla de ejemplo de la planilla de movilidad (Cartilla p. 27) trae 12 nombres y apellidos de trabajadores, sin DNI. Están en `cartilla-2025-0059` y `cartilla-2025-0060`; el `0059` está en el contexto de la Q15 del dev-set en baseline-pii.
- **Pendiente para mañana, en commit aparte:** enmascarar esos nombres. Hará falta correr al menos la Q15.

## Miércoles 16/12/2026 (17) · Cierre del día (feat/eval-diagnosis, sin push)

- **Experimentos, los tres descartados:**
  - `exp/query-rewrite`: traduce el vocabulario (11 → 15 de 19 fuentes), pero la fusión hace perder la fuente de la Q12;
  - `query-rewrite-w2`: mejora la recuperación, pero la generación empeora (Q3, Q4);
  - `exp/answer-prompt`: solo mejora la Q7.
- **Adoptado:** búsqueda densa exacta como default (HNSW variaba entre procesos) y enmascarado de datos personales en la ingesta (DNI, RUC 10, nombres listados).
- **Nueva referencia: baseline-pii**, con ✅ 11 · ⚠️ 2 · ❌ 5. Set ciego: 15 preguntas verificadas, sin versionar, sin correr.
- **Lecciones:**
  - el cuello de botella es la generación, no la recuperación;
  - la Q4 cambia con cambios mínimos;
  - el ruido vino de HNSW y no del reranker: medir cada etapa en procesos separados;
  - auditar cada artefacto en su forma (ids, no textos) y hacer ahí el control positivo.
- **En cola:**
  1. enmascarar los nombres de la p. 27;
  2. el cálculo por código para las preguntas calc;
  3. probar solo la regla 7;
  4. rewrite-w2, después de arreglar la generación;
  5. el enriquecimiento de chunks, en pausa.

## Jueves 17/12/2026 · Títulos cortados de las guías: regla y corrida title-fix (fix/title-paths)

- **Datos:** 3 títulos del #7 cortados: el ítem 2 (la «c)» de un inciso cerraba el paréntesis), el ítem 3 (la última línea, 1 pt menor) y el 5.2 (terminaba en coma). Los ids de la entrada del 15/12 se corrieron: hoy son los chunks `0028`–`0032` y `0146`.
- **Regla (solo guías, test con datos inventados):** dentro de un paréntesis abierto, «c)» o «ii)» no lo cierra; la línea siguiente puede ser 1 pt menor solo con el paréntesis abierto; un título que termina en coma sigue aunque la línea siguiente esté en mayúsculas.
- **Chunks:** 297, con los mismos ids. Cambian la ruta y el texto de 6 chunks (3 unidades del #7) y nada en los otros 6 documentos. `report_chunks` en verde. Índice reconstruido.
- **Limitación conocida:** en el #2 (norma con OCR, sin estilo), el título de la PRIMERA Disposición Complementaria Transitoria pierde sus 2 últimas líneas. Queda fuera para no tocar las normas.
- **Corrida** (`--label title-fix --compare` baseline-pii): 118,3 s. Cambian 8 de 18 respuestas (Q1, Q2, Q3, Q4, Q6, Q9, Q10 y Q17); calificación pendiente (Carlos).
- **Solo la Q17 tiene en su contexto un chunk cambiado (`0030`).** Q1 a Q10 cambian con los mismos chunks, en el mismo orden y con el mismo número de tokens en el prompt: es variación del LLM, no efecto de la regla. Q14 y Q15 tienen chunks cambiados en el contexto, pero no cambian.

## Jueves 17/12/2026 (2) · Ollama se actualizó solo; title-fix contra la nueva base (fix/title-paths)

- **Causa:** Ollama se actualizó solo de 0.40.22 a 0.40.23 hoy a las 07:42; el modelo es el mismo (`gemma4:26b`, digest `001e5dafc3c7`). title-fix (08:03) mezclaba la regla con la versión.
- **Ahora `summary` registra la versión de Ollama y el digest del modelo** (rama `chore/ollama-version`, con merge en esta rama).
- **baseline-ollama-0.40.23** (código y chunks de baseline-pii, sha `e854fb5a81ac`): cambian 8 de 18 respuestas (Q1, Q2, Q3, Q4, Q6, Q9, Q10 y Q17) con el mismo contexto. Q1–Q10 coinciden palabra por palabra con title-fix.
- **title-fix contra baseline-ollama-0.40.23:** cambia solo la Q17 (redacción de 3 viñetas; `0030` está en el contexto, sin citarse). Repetida, title-fix da las mismas 18 respuestas: con la misma versión, el LLM es determinista.
- **Corrección de la entrada anterior:** Q1–Q10 no eran variación aleatoria del LLM, sino efecto de la versión de Ollama.
- **Pendiente (Carlos):** calificar las 8 filas de baseline-ollama-0.40.23 y la Q17 de title-fix.
- **Actualizaciones automáticas de Ollama desactivadas** (Carlos), para que la versión no cambie entre corridas.
- **Lección:** fijar en cada corrida la versión del runtime, no solo la del modelo.

## Jueves 17/12/2026 (3) · Calificación de baseline-ollama-0.40.23 y title-fix (fix/title-paths)

- **baseline-ollama-0.40.23 (Carlos):** las 8 filas que cambian conservan el veredicto de baseline-pii. Q2 ❌ (olvida el 29,5 %), Q4 ⚠️ (le falta detalle, sin cálculo), Q9 ✅ (más detallada). Total ✅ 11 · ⚠️ 2 · ❌ 5, igual que baseline-pii.
- **title-fix:** la Q17 queda ✅; el resto se copia de baseline-ollama-0.40.23. Total ✅ 11 · ⚠️ 2 · ❌ 5: la regla de títulos no cambia la calidad.
- **Siguiente:** enmascarar los nombres de la p. 27 en una rama nueva desde `fix/title-paths`, comparada contra title-fix.

## Jueves 17/12/2026 (4) · title-fix pasa a ser la referencia (fix/title-paths)

- **Decisión (Carlos):** title-fix es la nueva referencia (✅ 11 · ⚠️ 2 · ❌ 5), con la regla de títulos y Ollama 0.40.23.
- **Nota:** la Q2 sigue ❌, ahora porque omite el tramo del 29,5 %, igual que la Q4. Refuerza la prioridad del cálculo por código para las preguntas calc.

## Jueves 17/12/2026 (5) · Nombres en tablas: enmascarado por estructura (fix/mask-names-p27)

- **Regla (sin lista de nombres):** en una tabla, cada celda bajo un encabezado «Nombres y apellidos» o «Apellidos y nombres» pasa a `[NOMBRE]`, en `table_rows` y en el texto. No se tocan: totales, «razón social», formularios etiqueta-valor. `report_chunks` falla si queda un nombre. Tests con datos inventados.
- **Detecta 3 chunks (2 tablas):** Cartilla p. 27 (`cartilla-2025-0059`, `0060`) y **`caso-rmt-0006`** (#8 p. 4, otra planilla de movilidad, 12 nombres).
- **Corrección de la auditoría del 16/12 (9):** la búsqueda por casos conocidos no vio `caso-rmt-0006`; la regla por estructura sí. Solo había entrado en un contexto en `exp-rrf-top8` (Q7); ninguna respuesta ni archivo versionado tiene esos nombres.
- **Chunks:** 297, con los mismos ids. Cambian solo esos 3 (`text`, `table_rows`, `n_tokens`); 0 rutas. Quedan 0 de 24 nombres en los chunks y en el índice. `report_chunks` en verde.
- **La Q15 no necesita distinguir trabajadores** (fuera de corpus): se usa `[NOMBRE]`.
- **Corrida** (`--label mask-p27 --compare` title-fix): 117,8 s. 0 de 18 respuestas cambian. La Q15 recibe `0059` enmascarado (6 483 → 6 473 tokens) y responde igual. ✅ 11 · ⚠️ 2 · ❌ 5.

## Jueves 17/12/2026 (6) · mask-p27 pasa a ser la referencia (fix/mask-names-p27)

- **Decisión (Carlos):** mask-p27 es la nueva referencia (✅ 11 · ⚠️ 2 · ❌ 5): regla de títulos, nombres de tablas enmascarados y Ollama 0.40.23.
- `docs/exp-pii-masking.md` describe ahora la regla por estructura.

## Jueves 17/12/2026 (7) · Cálculo por código, fase 1 (exp/calc-by-code)

- **Diseño aprobado** (`docs/exp-calc.md`): antes del LLM, catálogo cerrado (escala del RMT y UIT a soles), solo fase 1, espacio `{calculo}` vacío sin cálculo. Rama con rebase sobre `main` tras la fusión del PR #16.
- **Hallazgo previo:** la Q2 y la Q4 omiten el mismo tramo por causas distintas. Q4: generación (tiene la escala y la UIT en el contexto). Q2 y Q16: recuperación (no les llega ni el 29,5 % ni la UIT); quedan para la fase 2.
- **Implementado:** detector por reglas, cálculo con `Decimal`, 4 parámetros con su chunk de origen (`report_chunks` falla si faltan) y el sha256 del prompt en el jsonl (commit aparte). Tests con montos inventados.
- **Detector:** se activa solo en la Q4 del dev-set; en el set ciego, en ninguna (no se corrió).
- **Corrida** (`--label calc-phase1 --compare` mask-p27): 128,9 s. Cambia solo la Q4; las otras 17 reciben el prompt idéntico byte a byte (sha256). La Q4 da S/ 13 851,25 con sus pasos y citas, y pasa todos sus chequeos (recall de citas 1,0). Calificación pendiente (Carlos).

## Jueves 17/12/2026 (8) · calc-phase1: calificación y nueva referencia (exp/calc-by-code)

- **Calificación (Carlos):** Q4 ⚠️ → ✅: la cuenta, las fuentes y el aviso final, correctos. Total ✅ 12 · ⚠️ 1 · ❌ 5.
- **Decisión:** calc-phase1 pasa a ser el default y la nueva referencia. Se aprueba que el detector no se active con ingresos o ventas.
- **Alcance:** el detector no se activa en ninguna pregunta del set ciego; mejora 1 de 33 preguntas (dev-set y set ciego).
- **La Q2 y la Q16 siguen siendo un fallo de recuperación:** la escala y la UIT no llegan a su contexto. Siguiente: el diseño de la fase 2.

## Jueves 17/12/2026 (9) · Fase 2a: fuentes fijadas de las tasas; calc-phase2a, nueva referencia (exp/calc-by-code)

- **Qué es:** fijar las fuentes del dato central (tasas del RMT) en preguntas sin monto, no una mejora de la recuperación. El reranker las dejaba en los puestos 24 a 41 de 50. La solución general sigue siendo el enriquecimiento de chunks.
- **Implementado:** fuentes por referencia (`Carpeta RMT p. 3`, `DL 1269 art. 5`) más el dato que deben traer, resueltas como las fuentes esperadas (`find`, ahora en `src/refs.py`); `report_chunks` falla si una resuelve a ninguno o a más de uno.
- **Detector:** solo Q2 y Q16 del dev-set (no la Q3 ni la Q4); en el set ciego, en ninguna (no se corrió).
- **Corrida** (`--label calc-phase2a --compare` calc-phase1, Ollama 0.40.23): cambian solo la Q2 y la Q16; las otras 16, mismo sha256 de prompt.
- **Calificación (Carlos):** Q2 ❌ → ⚠️ (no dice que el 1 % va sobre los ingresos netos del mes) y Q16 ❌ → ⚠️ (falta el IGV 18 % y que grava ventas). 2 ❌ suben a ⚠️, 0 regresiones. Total ✅ 12 · ⚠️ 3 · ❌ 3.
- **Decisión:** calc-phase2a pasa a ser el default y la nueva referencia.
- **Comparador:** «1 %» no encontraba «1%» (falso negativo en la Q2). Ahora ignora los espacios, como dice `eval/README.md`; dev-set intacto.
- **Después:** consola en UTF-8 (sin `PYTHONIOENCODING`) y parámetros de la fase 1 por referencia, no por `chunk_id`; en ambos casos, los 18 prompts con el sha256 de calc-phase2a (sin LLM).

## Jueves 17/12/2026 (10) · Enriquecimiento de chunks: descartado en recuperación (exp/chunk-enrichment)

- **Criterio fijado antes de medir** (`docs/exp-enrichment.md`, paso 5). Prompt sin ajustar; 297 fragmentos en 14 min; muestra de 20 revisada por Carlos: ✅ 14 · ⚠️ 4 · ❌ 2.
- **Índice aparte** (`sunat_rmt_enriched`, `ENRICHED_INDEX = False`): el reranker lee el texto enriquecido y el LLM, siempre el original. El índice por defecto no cambia.
- **Resultado, sin LLM ni fases de cálculo:** 0 de Q2, Q4, Q8 y Q16 ganan una fuente (hacían falta 2); la Q6 (✅) pierde la única que tenía (veto a); fuentes en el contexto, 11 → 10 de 19 (veto b). Dos corridas idénticas.
- **Decisión según el criterio:** descartado; no se corre el LLM. La referencia sigue siendo calc-phase2a.
- **Causa:** casi todo el corpus habla de pagar impuestos, y el enriquecimiento también (195 de 297 dicen «pagar»). Suben las tablas de tasas y también sus competidoras. Ayuda en temas concretos: Q13 11 → 1, Q11 8 → 4.
- **No fue el truncado ni las preguntas repetidas:** 36 fragmentos pasan de 512 tokens, pero ninguna fuente se pierde por eso; los 48 con preguntas repetidas ocupan los mismos 35 puestos del top-10.
- **Lección:** enriquecer ayuda si las preguntas distinguen un fragmento de sus vecinos, no si solo traducen el tema común.

## Jueves 17/12/2026 (11) · Pendientes de extracción, para una rama propia (sin tocar)

Los encontró Carlos al revisar la muestra del enriquecimiento. Conteos de solo lectura sobre los 297 chunks:

1. **Llamadas a notas pegadas en celdas de tabla** («Descripción2», «Régimen MYPE Tributario3»): 7 llamadas en 6 tablas (7 de los 99 chunks de tabla): Carpeta RMT p. 17, 18 (dos) y 19 (`carpeta-rmt-0021` a `0025`) y Cartilla p. 29 y 37 (`cartilla-2025-0066` y `0091`). Corregido: el primer conteo decía 4 tablas, porque buscó por texto y no por tamaño y posición. Limitación: la llamada 6 está en la p. 19 y su nota, al pie de la p. 18, así que `[^19.6]` no apunta a la página de la nota.
2. **`dl1269-0003`:** texto duplicado en la definición de la Ley del Impuesto y un número de norma sin guion («1792004-EF»). Falta ver si viene del PDF o de la extracción.
3. **Chunks que terminan en dos puntos:** 20. En 11 el texto sigue en el chunk siguiente de su sección (como `cartilla-2025-0074` y `rs386-0007`); en 7 lo que sigue es una tabla, que va aparte por diseño; 2 son fórmulas de la norma («DECRETA:»).

## Jueves 17/12/2026 (12) · table-notes: llamadas a notas en celdas, nueva referencia (fix/extraction-defects)

- **Arreglo:** la regla de las llamadas a notas (dígito pequeño y elevado) se aplica también dentro de las celdas. Cambian solo los 7 chunks previstos; entre ellos, un número de ley alterado («311101» → «31110[^29.1]»).
- **Corrida** (`--label table-notes --compare` calc-phase2a, Ollama 0.40.23): cambian 3 de 18 respuestas (Q9, Q16 y Q17).
- **Calificación (Carlos):** Q9 ✅ y Q17 ✅ (misma información, otra redacción); Q16 ⚠️ → ❌ (no responde aunque tiene las tasas en el contexto). Total ✅ 12 · ⚠️ 2 · ❌ 4.
- **Q16, tres variantes con el resto del prompt idéntico:** «Descripción[^18.4]» → no cubren; «Descripción4» y «Descripción» → da las tasas. Cambia por un token en una tabla que no tiene que ver con la pregunta: es inestabilidad de generación, como la Q4 del 16/12, y no pérdida de información.
- **Decisión:** se adopta tal cual y table-notes pasa a ser la referencia. No se quitan las marcas en el prompt: no tiene una justificación general y solo serviría para la Q16.
- **Sube la prioridad de probar la regla 7** (cuándo el modelo dice que los documentos no cubren la pregunta). Ojo: en `answer_es.txt` eso lo fija la regla 3; la 7 trata de las premisas falsas. Por confirmar cuál se prueba.

## Jueves 17/12/2026 (13) · Definiciones en dos columnas, corrida definition-terms (fix/extraction-defects)

- **Causa:** en las listas «término : definición», la segunda línea del término se leía dentro de la definición de al lado. Era nuestro, no del PDF. Dos casos en los documentos digitales; en los dos escaneados no se puede medir (sin posiciones).
- **Arreglo:** esa línea vuelve a su término. Cambian solo `dl1269-0003` y `rs386-0007`; siguen siendo 297 chunks, con los mismos ids.
- **Limitación:** «1792004-EF», sin guion, está así en el PDF oficial. No se corrige.
- **Corrida** (`--label definition-terms --compare` table-notes, Ollama 0.40.23): cambian 3 prompts (Q15, Q16 y Q18) y 1 respuesta, la Q16, que vuelve a dar las tasas.
- **Lectura:** la Q16 ya tenía las tasas en el contexto; que responda no es mérito del arreglo, sino la misma inestabilidad de (12).
- **Calificación (Carlos):** Q16 ❌ → ⚠️ (las mismas tasas que en calc-phase2a, sin el IGV). Total ✅ 12 · ⚠️ 3 · ❌ 3.
- **Decisión:** definition-terms pasa a ser la referencia. Siguiente: la regla 3 del prompt (`exp/rule3`).

## Jueves 17/12/2026 (14) · Regla 3 del prompt: descartada (exp/rule3)

- **Diseño y criterio:** `docs/exp-rule3.md`, fijados en commits antes de correr. Un solo cambio: la regla 3, en `prompts/answer_es_rule3.txt`.
- **Control:** con la regla actual, la Q16 da las tasas en las 2 perturbaciones; deja de ser objetivo.
- **Corrida** (`--label rule3 --compare` definition-terms, Ollama 0.40.23): mismo contexto en 18 de 18; cambian 11 respuestas, sin calificar: descartado por su objetivo (Carlos).
- **Objetivo:** la Q7 se sigue negando, con la misma respuesta. La Q14, la Q15 y la Q18 también se niegan, como deben.
- **Decisión según el criterio:** descartada. El default sigue siendo `answer_es.txt` y la referencia, definition-terms.
- **Sensibilidad al prompt:** cambiar una regla movió 11 de 18 respuestas (12 de 18 con answer-prompt, el 16/12) sin mover la que se buscaba. Un efecto: la Q3 cita la p. 5 de la Carpeta para un dato que está en las pp. 3-4.
- **Pista para la Q7:** solo respondió en answer-prompt, que también cambiaba la regla 7 (premisas falsas). Con la regla 3 sola no basta.

## Jueves 17/12/2026 (15) · Regla 7 del prompt: descartada (exp/rule7)

- **Diseño y criterio:** `docs/exp-rule7.md`, fijados en commits antes de correr. Un solo cambio: la regla 7, en `prompts/answer_es_rule7.txt`.
- **Control:** con la regla actual, la Q7 se niega en sus 2 perturbaciones.
- **Corrida** (`--label rule7 --compare` definition-terms, Ollama 0.40.23): mismo contexto en 18 de 18; cambian 10 respuestas, sin calificar: descartado por su objetivo.
- **Objetivo:** la Q7 se sigue negando, con la misma respuesta. La Q14, la Q15 y la Q18 también se niegan, como deben.
- **Decisión según el criterio:** descartada. El default sigue siendo `answer_es.txt` y la referencia, definition-terms.
- **Balance de la Q7:** ni la regla 3 ni la 7 por separado la mueven. Solo respondió con las dos cambiadas a la vez (answer-prompt, 16/12), sin citar su fuente.
- **Balance del prompt:** tres cambios de reglas movieron 12, 11 y 10 respuestas de 18, y ninguno se adoptó.

## Jueves 17/12/2026 (16) · Cierre de los ajustes del prompt; la Q7, limitación conocida (exp/rule7)

- **Limitación conocida:** la Q7 (premisa falsa: un número de trabajadores para el RMT) se niega aunque su fuente está en el contexto (`dl1269-0002`, puesto 2). Debería corregir la premisa.
- **Decisión (Carlos):** se cierran los ajustes del prompt para este proyecto. Queda `answer_es.txt`.
- **Por qué:** tres cambios de reglas (3 y 7 juntas, solo la 3, solo la 7) movieron 12, 11 y 10 respuestas de 18, y ninguno se adoptó. Seguir sería sobreajustar al dev-set.
- **Siguiente:** el corte de `cartilla-2025-0016` (`fix/cartilla-0016`). Después, el set ciego, con el sistema cerrado y un plan de corrida aprobado antes.

## Jueves 17/12/2026 (17) · `cartilla-2025-0016`, limitación conocida; plan del set ciego (fix/cartilla-0016)

- **El corte:** el chunk termina en la frase que introduce una lista de requisitos, y el siguiente (`0017`) empieza en «a)» sin ella. Es el único de los 11 casos en que la frase no se repite.
- **Causa:** la frase sola mide 20 tokens y cabría en el solapamiento (80), pero está unida a los dos párrafos anteriores (111 en total). El espacio entre ellos es 0,72 de la altura de línea y el umbral es 0,75.
- **Decisión (Carlos):** limitación conocida. No se toca el umbral de 0,75.
- **Candidato para después del set ciego:** si un chunk empieza con un ítem de lista y la frase de entrada no entró en el solapamiento, anteponérsela.
- **Set ciego:** plan aprobado (`docs/plan-blind-run.md`). Sus resultados van a una carpeta ignorada por git; se publican solo los totales y la tabla por tipo. Las citas no cambian el veredicto, igual que en el dev-set: van en una columna aparte.

## Jueves 17/12/2026 (18) · Set ciego: corrida única y calificación (eval/blind-run)

- **Corrida** (`--label blind --questions eval/blind-set.xlsx`, commit `5d1f8c9`): las 9 comprobaciones previas en verde; 15 de 15 respuestas en 106,8 s, sin repeticiones. Resultados en `eval/blind-results/`, sin versionar.
- **Calificación (Carlos), mismo criterio que el dev-set:** ✅ 9 · ⚠️ 4 · ❌ 2 de 15; 1 error de cita, anotado aparte. Dev-set: ✅ 12 · ⚠️ 3 · ❌ 3 de 18.
- **Por tipo:** `norm` 3 · 0 · 1; `guide` 2 · 2 · 0; `partial` 0 · 1 · 1; `out_of_scope` 2 · 0 · 0; `calc`, `false_premise` y `table`, una fila cada uno. Tabla completa en `docs/plan-blind-run.md`.
- **Fallo más grave, B3 (`norm`):** presenta como vigente un artículo derogado, aunque el fragmento que recibió trae la derogación. Es de generación, no de recuperación.
- **Límites:** el set no es del todo ciego (se leyó para verificarlo y para el diseño del cálculo); n pequeño, sin conclusiones de los tipos con 1 o 2 filas; una sola corrida. Desde ahora deja de ser ciego.

## Viernes 18/12/2026 · `check_evidence` sobre el dev-set: 4 filas marcadas, duda abierta en Q4 y Q12 (eval/demo-set)

- **Qué se hizo:** `scripts/check_evidence.py` sobre una copia del dev-set. Busca cada cita en las páginas de `expected_sources`, con el texto del original digital. Es una ayuda, no un veredicto. El dev-set no se tocó.
- **Resultado:** de las 15 filas con evidencia, 11 `OK` y 4 marcadas.
- **Q9 y Q11, `NO_ENCONTRADA`:** la cita no es literal. La Q9 resume el texto de la página; la Q11 copia la salida del OCR, con una nota.
- **Q4 y Q12, `OK; OTRA_PAGINA`:** la primera cita está en su página; la segunda es de un documento que no figura en `expected_sources` (Q4: Caso práctico p. 12; Q12: Cartilla p. 4).
- **Duda abierta:** ¿la fuente perdida en el diagnóstico de la Q4 y la Q12 era una fuente que faltaba en `expected_sources`? Lo anotado como perdido fue la Cartilla p. 3 (Q4) y la Carpeta p. 15-16 (Q12).
- **Sin conclusión todavía:** se revisa al cerrar.

## Viernes 18/12/2026 (2) · Set de demo: corrida única y calificación (eval/demo-set)

- **Corrida** (`--label demo --questions eval/demo-set.xlsx`, commit `4434e51`): comprobaciones previas en verde; 22 de 22 respuestas en 113,5 s, sin errores ni repeticiones. Resultados en `eval/demo-results/`.
- **Calificación (Carlos):** ✅ 17 · ⚠️ 1 · ❌ 4 de 22. No es ciego: no se suma al dev-set ni al set ciego.
- **Por tipo (✅ · ⚠️ · ❌):** `guide` 5 · 0 · 0; `norm` 4 · 0 · 0; `table` 2 · 0 · 1; `calc` 1 · 0 · 1; `cross_doc` 1 · 0 · 1; `partial` 2 · 0 · 0; `false_premise` 0 · 1 · 1; `out_of_scope` 2 · 0 · 0.
- **Por capa:** generación 3 (Q14, Q19, Q20); extracción 1 (Q11: el OCR perdió la cabecera de dígitos del #5, como en la Q11 del dev-set); recuperación 1 (Q15: no llegó el art. 9 del D. Leg. 1269; además, no usó el art. 8 del reglamento, que sí llegó).
- **La generación es la capa débil:** en 4 de 5 fallos la fuente estaba en el contexto (todos menos la Q15, que tenía una de dos). En la Q11 estaba, pero ilegible por el OCR.
- **Patrón, premisas falsas:** la Q19 y la Q7 del dev-set se niegan; la Q20 acepta la premisa. Las tres tenían la fuente en el contexto.
- **Q2:** la `expected_answer` pedía de más (las formas de pago). Anotado, sin cambiarla. **Q8:** correcta pero larga; el estilo queda fuera del criterio.

## Viernes 18/12/2026 (3) · Export de datos para la web (web/export)

- **Qué es:** `scripts/export_web.py` escribe `web/data/` (6 JSON) desde los Excel calificados del dev-set y del set de demo, sin LLM: el veredicto es de ese texto exacto. Plan en `docs/plan-web-export.md`.
- **Decisión (Carlos), opción C:** las normas se publican completas; de las guías, extractos de hasta 300 caracteres con enlace al PDF oficial, centrados en la evidencia si el fragmento la contiene. Son 161 de 297 fragmentos, 118 con extracto.
- **Datos personales:** `src/pii.py` no cubre los nombres en texto corrido, y un extracto de la Cartilla traía uno («la señora …»). Se enmascara solo en el export, para no cambiar los fragmentos del sistema congelado; el `--check` lo busca en todo lo publicado.
- **Q16 del dev-set, corregida a recuperación:** ningún fragmento de su contexto menciona el IGV. El chequeo automático daba la fuente por presente porque acepta cualquier fragmento de la página citada (falso positivo).
- **Capas de los 11 fallos (aprobadas por Carlos):** generación 5, recuperación 4, extracción 2.
- **Set ciego:** solo sus cifras y la frase sobre B3 del README. Excepción del chequeo de fugas: las líneas de sus respuestas no se buscan en `chunks.json`, que solo tiene texto oficial, porque una respuesta que cita una norma coincide con ella.
- **`--check` en verde**, sin Ollama: 40 preguntas, iguales a los Excel.

## Viernes 18/12/2026 (4) · Identidad visual del sitio (web/visual)

- **Por qué:** el sitio heredó tal cual el estilo del proyecto 1 y se sentía repetido y sin imágenes. Decisión (Carlos): misma marca, motivo propio.
- **Cambios:** cuadrícula de cronograma en lugar de la celosía andina; caso estrella animado en la portada y en `/pdf-dificiles/` (el OCR pierde la cabecera, luego se marcan la fecha respondida y la correcta); un pictograma SVG por problema; tarjetas y barras que se asientan al hacer scroll en el resto.
- **Imágenes:** dibujadas en SVG, sin recortes de los escaneos ni cifras escritas a mano. Excepción aprobada por Carlos: el recorte del escaneo sintético del #5 en la portada (`scripts/export_web_scan.py`), rotulado como de prueba.
- **Revisado** a 390 y 1280 px, claro y oscuro, y con movimiento reducido (cuadro final). Sin dependencias nuevas.

## Viernes 18/12/2026 (5) · Escáner y rayos X (web/visual)

- **Por qué:** las maquetas planas se veían genéricas y por debajo del portafolio y del sitio de SUNEDU. Se tomó su lenguaje: una pieza firma con profundidad, el objeto real enmarcado e interacción con sentido.
- **Decisión (Carlos):** dos prototipos, los dos al sitio. Portada: el escaneo en perspectiva cruzado por un escáner, con las cajas del OCR y la respuesta equivocada. Caso estrella: visor antes/después entre el escaneo y lo que leyó el OCR.
- **Datos:** el visor muestra las 84 fechas tal como se indexaron (`chunks.json`), con sus errores; de la cabecera solo quedó «RUC OBLIGACIÓN 4y5», sin columna. La cuadrícula del escaneo se midió sobre sus píxeles.
- **Estilos:** el ámbar entra solo como color del escáner; el acento del sitio se decide al final.

## Viernes 18/12/2026 (6) · Paleta Gaceta y tipografía propia (web/visual)

- **Por qué:** el sitio seguía con la marca del proyecto de SUNEDU (bermellón, azul marino, Syne y Sora), y el acento era el mismo rojo que «Fallo» (tono 5° contra 5°, contraste 1,1–1,3 entre ellos): botones, enlaces y etiquetas de capa se leían como errores.
- **Decisión (Carlos):** entre tres hojas de propuesta, tipografía de «Laboratorio» (Bricolage Grotesque, Onest, Martian Mono) con la paleta «Gaceta A · Profunda»: tinta, papel y turquesa TERÁN como único acento.
- **Cambios:** el rojo queda solo para fallos; etiquetas de capa neutras; veredictos con disco sólido; barras en segmentos; manija del visor a 4,3:1 en claro (antes 2,8:1).
- **Control:** todo par de texto y fondo cumple AA (mínimo 5,1:1 en claro, 7,1:1 en oscuro); 7 páginas revisadas en 390 y 1280 px, oscuro y claro.

## Viernes 18/12/2026 (7) · Íconos, movimiento y estados más vivos (web/visual)

- **Por qué:** Carlos veía el sitio plano fuera de la portada: barras pastel, sin íconos, y los nodos del pipeline en claro eran círculos sólidos pesados.
- **Cambios:** colores de estado más saturados (todos AA); `lucide-react` (ISC) para íconos en cabeceras, sets, capas, pasos del pipeline y criterios; nodos del pipeline como anillos con el ícono del paso; barras que crecen al entrar en pantalla; sellos en los veredictos; halo al pasar el mouse.
- **Control:** 41 tests, build y capturas en claro y oscuro; con movimiento reducido nada se mueve.

## Viernes 18/12/2026 (8) · Publicación, portafolio y documentación (docs/readme-playbook)

- **Sitio publicado:** https://rag-sunat-pdf.vercel.app, desde la terminal (`pnpm dlx vercel --prod`). El plan Hobby no despliega repos privados de una organización: un merge no actualiza el sitio.
- **Antes de publicar:** un solo estilo de ícono, el anillo con halo de los nodos del pipeline, también en las secciones; el pie dice «Proyecto personal». PR #27 y #28.
- **Portafolio:** ficha del proyecto con una cifra por set. El recorte del escaneo sintético se extiende a las capturas de la portada en ese repo (aprobado por Carlos).
- **README:** era mucho más corto que el del proyecto anterior y sin imágenes. Ahora explica los problemas de los PDF, el pipeline, las capas y los experimentos.
- **Gráficos:** `scripts/readme_images.py` los dibuja desde `web/data/`; un test falla si quedan desactualizados.
- **Playbook:** no se tocaba desde el 16/12. Se agregan las fases, la lectura de PDF, el cálculo por código, la corrida ciega, el set de demo y la publicación.
- **Pendiente:** la imagen para compartir del sitio conserva la paleta anterior (bermellón y azul marino).

## Viernes 18/12/2026 (9) · Imagen para compartir con el diseño actual (web/share-image)

- **Causa:** `web/scripts/brand-images.mjs` tenía los colores y las fuentes escritos a mano, así que el rediseño no llegó a la imagen.
- **Arreglo:** toma los colores y la retícula de `globals.css`, y las cifras del caso de `web/data/`. Las fuentes y los textos siguen escritos en el script: si cambian en el sitio, hay que cambiarlos ahí.
- **Imagen:** la misma fila del cronograma, antes y después del OCR, con el haz del escáner. Son celdas dibujadas, no el escaneo.
- **Pendiente:** volver a desplegar el sitio.

## Viernes 18/12/2026 (10) · Cierre de pendientes (docs/close-pending)

- **Imagen para compartir:** sitio desplegado de nuevo. La imagen pública es idéntica a la del repo; se cierra el pendiente de (8) y (9).
- **`docs/corpus.md`:** decía que los escaneados aún no se generaban. Ahora describe cómo se generan, con los valores de `src/config.py`.
