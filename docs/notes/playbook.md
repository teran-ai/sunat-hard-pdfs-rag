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
- **Evolución:** base 8 · 4 · 6 → A 10 · 2 · 6 → above_far **11 · 2 · 5** (✅ · ⚠️ · ❌).

## 6. Diagnóstico por capas y experimentos de recuperación

- **Primero la capa, después el arreglo.** De las 7 filas no correctas de above_far:
  - 4 se pierden en el reranker (Q2, Q4, Q8, Q16);
  - 2 fallan en la generación con la fuente en el contexto (Q7, Q13);
  - 1 falla en la extracción (Q11).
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
- **Siguiente idea:** enriquecer cada fragmento al indexar con preguntas en lenguaje de pyme
  (`docs/exp-enrichment.md`). Hace la traducción una sola vez y sin fusionar listas.

## 7. Lista de control para un corpus difícil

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
