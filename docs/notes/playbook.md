# Playbook: RAG local sobre PDF difíciles de SUNAT

Apuntes de estudio sobre cómo se construyó este RAG, fase por fase: qué se decidió, por qué, y qué falló en el
camino. Sirven para repasar los conceptos y repetir el método en otro corpus. Las cifras son de este repo (ver
`docs/bitacora.md`); el método completo de evaluación está en `docs/playbook.es.md`.

## 0. Idea general

Este proyecto repite el método del RAG de normativa universitaria, pero con documentos que cuesta leer: tablas,
escaneados y páginas a varias columnas. La pregunta de fondo es **cuánto empeora un RAG cuando el PDF es difícil, y
en qué capa se pierde la respuesta**.

**Regla de trabajo:** un experimento a la vez, mirar los datos antes de cambiar algo, y lo que no se adopta queda
como opción apagada y anotado en la bitácora.

## 1. Corpus (fase 1)

- **Un solo tema:** el Régimen MYPE Tributario (RMT). Son 7 documentos indexables, congelados como «vigentes al
  14/12/2026» (`docs/corpus.md`), con sha256 fijado en `src/corpus.py`.
- **Mezcla de dificultades a propósito:** normas digitales, guías con tablas, páginas a columnas y dos escaneados
  sintéticos (#2 y #5), hechos desde el original con ruido, desenfoque y rotación, con semilla fija. Como se conoce el
  texto original, se puede medir cuánto pierde el OCR.
- **Los PDF no se versionan** (`data/`): son de terceros. Se documenta de dónde bajarlos.

## 2. Extracción (fase 1)

| Problema | Síntoma | Solución |
|---|---|---|
| El OCR lee `°` como `9` | «art. 85°» → «859»: recall de números del #2 en 74 % con un CER de solo 0,4 % | Corrección general tras «artículo» y en listas de artículos, solo sobre texto de OCR: 74 % → 97,6 % |
| Páginas a columnas (#3, #4) | Dos normas intercaladas | Recortar por columna con `layout="columns"` por documento: continuidad del #3 46,5 % → 90,3 % |
| Tablas | Filas mezcladas con el texto | `find_tables` aparte, y se quitan del flujo de texto para que no salgan duplicadas |
| Tabla sin contexto | Dos cronogramas idénticos salvo las fechas; a quién aplica cada uno está en el párrafo de arriba | Cada tabla lleva su ruta y su contexto; regla `above_far` cuando el párrafo queda lejos |
| Página con imagen grande | El OCR reemplazaba una capa de texto buena | OCR solo en escaneados y en páginas sin texto |
| Notas al pie | La llamada se pegaba al número anterior y cambiaba una ley citada | Llamada `[^página.n]` y la nota en un párrafo propio |

**Lecciones:**
- Un CER bajo puede esconder números de artículo rotos. En documentos legales, la cifra que importa es el **recall
  de números**.
- Una regla ajustada sobre el mismo documento con que se mide puede estar sobreajustada. Se valida en un documento no
  visto: el #1 escaneado dio 16 reemplazos correctos y 1 falso.
- Hay límites que se aceptan: los 8 encabezados de dígitos del RUC del #5 no se recuperan con ninguna opción de OCR
  probada.

## 3. Fragmentación (fase 1)

- **Máximo 600 tokens**, contados con el tokenizador de bge-m3. Cada fragmento lleva su ruta (documento > capítulo >
  artículo) en el encabezado.
- **Cada tabla es un fragmento** con su ruta y su contexto.
- **Las rutas importan:** los títulos partidos en dos líneas o en dos estilos dejaban rutas cortadas o equivocadas.
  Cada caso encontrado a mano se convirtió en una regla general con test, nunca en un caso fijo.
- **Lección:** revisar a mano una muestra (40 fragmentos) encuentra errores de sentido que las métricas de tamaño no
  ven.

## 4. Búsqueda y generación (fase 2)

- **Configuración heredada del proyecto anterior:**
  - bge-m3 en Chroma trae 50 candidatos;
  - `bge-reranker-v2-m3` los reordena y quedan los top-10, con máximo 4 por documento y hasta 2 extra;
  - `gemma4:26b` en Ollama: temperatura 0, seed 42, `num_ctx` 12288.
- **Top-8 → top-10** (corrida A): las correctas pasaron de 8 a 10 de 18, sin empeorar ninguna. Se subió `num_ctx` para
  que el prompt no pase del 90 % del contexto.
- **El reranker trunca a 512 tokens.** 82 de los 297 fragmentos lo superan. Se midió que no explica las fuentes
  perdidas, pero hay que vigilarlo si los fragmentos crecen.

## 5. Evaluación

- **Set de desarrollo congelado:** 18 preguntas con fuente, evidencia y términos clave. Incluye fuera de alcance,
  parciales, premisa falsa y una que debe fallar por el OCR (Q11).
- **Calificación manual:** ✅ / ⚠️ / ❌. Los chequeos automáticos solo guían la revisión.
- **Piso de ruido:** la misma corrida repetida cambió 0 de 18 respuestas. Sin esa medida no se puede saber si un
  cambio viene del experimento o del azar.
- **Calificar solo lo que cambia:** `--compare` copia el veredicto de las filas iguales.
- **Evolución (✅ · ⚠️ · ❌):** base 8 · 4 · 6 → A 10 · 2 · 6 → above_far 11 · 2 · 5 → calc-phase1 12 · 1 · 5 → calc-phase2a
  12 · 3 · 3 → table-notes 12 · 2 · 4 → definition-terms **12 · 3 · 3**, la referencia final.
- **Cálculo por código** (`docs/exp-calc.md`): si la pregunta trae una renta neta, el código calcula el impuesto antes del
  LLM (fase 1: Q4 ⚠️ → ✅); si pide las tasas sin monto, fija sus fuentes en el contexto (fase 2a: Q2 y Q16 ❌ → ⚠️). Se
  adoptó porque solo cambiaron esas tres, sin regresiones y con el mismo prompt en las demás. Es una ruta fija, no una
  mejora de la búsqueda: no se activa en ninguna pregunta del set ciego.

## 6. Diagnóstico por capas y experimentos de recuperación

- **Primero la capa, después el arreglo.** De las 7 filas no correctas de above_far:
  - 4 se pierden en el reranker (Q2, Q4, Q8, Q16);
  - 2 fallan en la generación con la fuente en el contexto (Q7, Q13);
  - 1 falla en la extracción (Q11).
- **La Q13, dos capas en orden:** en la base, el reranker dejaba fuera su fuente; el top-10 la metió en el contexto, en el
  puesto 10. Desde entonces falla la generación: se negó en las 17 corridas que la tenían, también en la única que la subió
  al puesto 3 (`query-rewrite-w2`). La bitácora lo llamó «problema de contexto» por el puesto bajo, pero subirla no bastó.
  El enriquecimiento la llevó del 11 al 1 sin correr el LLM, así que no dice si habría respondido.
- **El patrón de las 4 de recuperación:** el dueño de pyme pregunta «cuánto pago» o «% de mis ganancias», y la norma
  dice «tasa» o «renta neta». La búsqueda densa sí las encuentra entre los 50 candidatos; es el reranker el que las
  baja.
- **Reescribir la pregunta (multi-query):** el LLM escribe 3 variantes con el vocabulario de la norma. Las fuentes en
  el contexto subieron de 11 a 15 de 19 (con peso 2 para la pregunta original, a 16), pero la Q12, que era ✅, perdió
  su fuente en ambos casos. Se descartó **por la fusión de listas, no por la traducción**.
- **Medir la recuperación antes de gastar una corrida con el LLM:** una tabla con el puesto de cada fuente antes y
  después, incluidas las filas que ya estaban bien.
- **Igualar los efectos secundarios:** con variantes, el código no agregaba los 2 chunks extra. Hubo que igualarlo
  para cambiar una sola cosa.
- **Perder la fuente no es lo mismo que responder mal:** la Q5 es ✅ sin su fuente esperada. El criterio de
  recuperación es más estricto que el veredicto, y eso está bien si se sabe.
- **Enriquecer los fragmentos (17/12 (10), descartado):** el LLM escribe, al indexar, 3 preguntas y unas palabras clave
  en lenguaje de pyme para cada fragmento. Hace la traducción una sola vez y sin fusionar listas
  (`docs/exp-enrichment.md`).
  - **Criterio previo, solo de recuperación:** al menos 2 de Q2, Q4, Q8 y Q16 ganan una fuente; ninguna ✅ pierde todas
    las suyas; el total de fuentes en el contexto no baja.
  - **Resultado:** 0 de 4 ganan una fuente, la Q6 (✅) pierde la única que tenía y el total baja de 11 a 10 de 19. No se
    corrió el LLM para responder.
  - **Causa:** casi todo el corpus habla de pagar impuestos, y el enriquecimiento también (195 de 297 fragmentos dicen
    «pagar»). Suben las tablas de tasas y también sus competidoras. En temas concretos sí ayudó: Q13 del puesto 11 al 1,
    Q11 del 8 al 4.
  - **Lección:** enriquecer ayuda si las preguntas distinguen un fragmento de sus vecinos, no si solo traducen el tema
    común.

## 7. Defectos de extracción tardíos

Con el sistema ya evaluado, aparecieron defectos que venían de la fase 1. Los encontró Carlos al leer la muestra de 20
fragmentos del enriquecimiento, que se revisaba para otra cosa.

| Defecto | Síntoma | Arreglo | Efecto en el dev-set (✅ · ⚠️ · ❌) |
|---|---|---|---|
| `table-notes`: llamadas a notas en celdas | El número de la nota se pegaba a la palabra o al número de la celda, y alteraba un número de ley | La regla de dígito pequeño y elevado se aplica también dentro de las tablas; cambian 7 fragmentos | 12 · 3 · 3 → 12 · 2 · 4 (la Q16 deja de responder) |
| `definition-terms`: definiciones en dos columnas | La segunda línea del término se leía dentro de la definición de al lado | Esa línea vuelve a su término; cambian 2 fragmentos | 12 · 2 · 4 → 12 · 3 · 3 (la Q16 vuelve a responder) |

- **Una revisión a ojo encontró lo que las métricas no veían.** Los chequeos automáticos estaban en verde: el tamaño, el
  número de fragmentos y las fuentes eran correctos; lo equivocado era el texto.
- **Se adoptaron por ser correctos, no por el puntaje.** `table-notes` bajó el total y se quedó, porque la Q16 tenía las
  tasas en el contexto: falló la generación. Por lo mismo, que volviera a responder no es mérito de `definition-terms`.
- **Contar por la causa, no por el texto:** la primera búsqueda, por texto, dio 4 tablas con el defecto; por tamaño y
  posición del dígito eran 6.
- **Limitación conocida, `cartilla-2025-0016`:** el fragmento termina en la frase que introduce una lista, y el siguiente
  empieza en «a)» sin ella. La frase sola (20 tokens) cabría en el solapamiento (80), pero va unida a los dos párrafos
  anteriores (111 en total), porque el espacio entre ellos es 0,72 de la altura de línea y el umbral es 0,75. Es el único
  de 11 casos en que la frase no se repite, y no se movió un umbral general por un solo caso.

## 8. Ajustes del prompt y cuándo parar

El objetivo era que el modelo no dijera «no cubren» con la fuente en el contexto. Se probaron la regla 3 (cuándo negarse)
y la regla 7 (premisas falsas):

| Cambio | Respuestas movidas | Resultado | Decisión |
|---|---|---|---|
| Reglas 3 y 7 juntas (`answer-prompt`) | 12 de 18 | De las 3 objetivo (Q4, Q7 y Q13) solo mejora la Q7, a ⚠️ y sin citar | Descartado |
| Solo la regla 3 (`rule3`) | 11 de 18 | La Q7 se sigue negando | Descartado |
| Solo la regla 7 (`rule7`) | 10 de 18 | La Q7 se sigue negando | Descartado |

- **Un cambio pequeño mueve más de la mitad de las respuestas**, y no necesariamente la que se buscaba. El ruido no lo
  explica: con la misma configuración y la misma versión de Ollama, las respuestas se repiten.
- **Determinista no es estable.** La Q16 pasó de dar las tasas a negarse por la marca de una nota en una tabla ajena a la
  pregunta, con el resto del prompt idéntico. Un solo acierto o fallo puede depender de un detalle así.
- **Control antes de la variante:** correr la regla actual con cambios neutros del prompt. La Q16 respondió en los dos y
  dejó de ser objetivo: lo que parecía un fallo de la regla era inestabilidad.
- **Si falla el objetivo, se descarta sin calificar el resto.** El criterio escrito antes ahorra ese trabajo.
- **Cuándo parar:** tres cambios, ninguno adoptado, siempre sobre las mismas 18 preguntas. Seguir hasta que la Q7
  respondiera habría sido sobreajustar al dev-set. Se cerró con `answer_es.txt` y la Q7 como limitación conocida.

## 9. Set ciego

- **Plan aprobado antes** (`docs/plan-blind-run.md`): qué se congela, con su sha256; las comprobaciones previas; cuándo se
  puede repetir (solo por un fallo técnico); cómo se califica y qué se publica, sea cual sea el resultado.
- **Corrida única (17/12):** las 9 comprobaciones previas en verde y 15 de 15 respuestas en 106,8 s, sin repeticiones.

| Set | n | ✅ | ⚠️ | ❌ |
|---|---|---|---|---|
| Set ciego | 15 | 9 | 4 | 2 |
| Dev-set (`definition-terms`), usado para ajustar | 18 | 12 | 3 | 3 |

- **Cómo leerlo:** 9 de 15 frente a 12 de 18. No hay un desplome fuera del dev-set, pero con n tan pequeño y otra mezcla de
  tipos tampoco se puede afirmar que rindan igual.
- **Las citas se cuentan aparte:** 1 error de cita, que no cambia el veredicto, igual que en el dev-set.
- **El fallo más grave, B3 (`norm`):** presenta como vigente un artículo derogado, aunque el fragmento que recibió trae la
  derogación. Es de generación, no de recuperación. Es peor que negarse: parece una respuesta válida.
- **Límites:**
  - no es del todo ciego: se leyó para verificarlo y para diseñar el cálculo por código;
  - los tipos con 1 o 2 filas no permiten conclusiones;
  - es una sola corrida de un sistema sensible a cambios mínimos;
  - ya se usó: una mejora posterior necesita un set nuevo.

## 10. Lista de control para un corpus difícil

1. Inventario de fuentes con enlace, versión, vigencia y sha256.
2. Si hay escaneados, crear versiones sintéticas desde originales digitales para medir el OCR contra la verdad.
3. Medir el recall de números, no solo el CER.
4. Columnas y tablas: decidir por documento y medir la continuidad del texto.
5. Cada tabla con su contexto; revisar a mano las que se parecen entre sí.
6. Revisar una muestra de fragmentos a mano; cada error encontrado se vuelve una regla general con test.
7. Set de evaluación congelado antes de ajustar; medir el piso de ruido.
8. Diagnosticar la capa de cada fallo antes de proponer un arreglo.
9. Medir la recuperación antes que las respuestas; criterio de adopción escrito antes de ver resultados.
10. Un experimento a la vez; lo descartado queda registrado con su causa.
11. Volver a leer fragmentos a ojo después de la primera evaluación, no solo al fragmentar; un arreglo de extracción se
    adopta por ser correcto, no por el puntaje.
12. Antes de cambiar el prompt, probar el actual con cambios neutros; después, contar cuántas respuestas se mueven. Si
    varios cambios seguidos no se adoptan, parar y anotar la limitación.
13. Set ciego al final: plan aprobado, sistema congelado, una sola corrida y resultado publicado sea cual sea.
