# Playbook

[English version](playbook.md)

Cómo se trabaja en este RAG, paso a paso, y los prompts de trabajo que guiaron cada fase, generalizados para poder
reutilizarlos en otro RAG. La bitácora de lo hecho y decidido, con las cifras, está en `docs/bitacora.md`.

## Las fases

| Fase | Qué sale | Qué hace falta para pasar a la siguiente |
|---|---|---|
| 1. Corpus | Documentos oficiales con su sha256 fijado, y cuáles son difíciles y por qué | La lista queda congelada, con su fecha |
| 2. Extracción | Texto, columnas, tablas y OCR, medidos contra una referencia | Los números del texto sobreviven; las tablas se revisaron a mano |
| 3. Chunking | Chunks con su ruta y sus páginas | Los chequeos automáticos pasan y una persona leyó una muestra |
| 4. Línea base | Una corrida calificada con la configuración del proyecto anterior | Cada fila fallida tiene su capa |
| 5. Experimentos | Un cambio a la vez, adoptado o descartado con sus cifras | Las ideas que quedan solo mueven ruido |
| 6. Corrida ciega | Una corrida con todo congelado | Nada: después no se ajusta |
| 7. Set de demo y sitio | Preguntas que se pueden publicar, con sus fallos | Los datos exportados pasan sus chequeos |

## Ingesta

### Leer PDF difíciles

1. **Conserva una referencia.** Para medir el OCR hace falta el texto exacto. Aquí todos los documentos vigentes tenían capa
   de texto, así que dos se rasterizaron (200 dpi, ruido, rotación leve, semilla fija) y solo se indexó el escaneado. Di que
   son sintéticos donde se muestre uno.
2. **Mide los números, no solo los caracteres.** El decreto escaneado tenía un error por carácter de 0,4 % y había perdido el
   26 % de sus números: leía el `°` como `9`. En un texto legal, la cifra que importa es el recall de números.
3. **Corrige solo lo que pasó por OCR**, con reglas generales y nunca sobre una capa de texto. Después valida en un escaneado
   que no se usó para escribir la regla (aquí 93,5 % → 97,1 %, con 1 corrección falsa) y anota el falso positivo.
4. **Las columnas se indican por documento** (`layout="columns"` en `src/corpus.py`), sin detección automática.
5. **Las tablas se extraen aparte** y se quitan del flujo de texto, para que no salgan ni duplicadas ni rotas. Cada tabla
   lleva el párrafo que la introduce: dos cronogramas eran idénticos salvo las fechas.
6. **El OCR es el último recurso:** solo para escaneados y páginas sin texto. Una capa de texto que existe es mejor que su
   OCR.
7. **Si nada lo arregla, se deja abierto.** Ninguna opción recuperó la cabecera del cronograma escaneado sin dañar el otro
   escaneado. Es una limitación conocida, con una pregunta del set de desarrollo que se espera que falle.

### Revisar los chunks a mano

Las métricas de tamaño no ven los errores de sentido. Una persona leyó una muestra de 40 chunks (tablas, OCR, al azar y
sospechosos) y encontró lo que ningún chequeo había visto: títulos cortados, números de nota pegados a un número de ley,
rutas equivocadas. Cada hallazgo se convirtió en una regla general con su test, nunca en un caso especial para un chunk.

### Datos personales (paso estándar)

Antes de partir en chunks un corpus nuevo, y cada vez que cambie un documento:

1. Buscar datos personales en el texto de cada página: números de identidad con etiqueta (DNI), números
   tributarios de personas naturales (RUC 10, que contiene el DNI), correos y teléfonos, y los nombres que los
   acompañan. Se reporta documento y página, nunca los valores.
2. Auditar todo lo versionado (cada blob del historial de git, con las hojas de cálculo leídas celda por celda) con
   un control positivo: la misma búsqueda debe encontrar los datos en el texto fuente. Audita en la forma en que el
   dato se guarda en cada artefacto (texto, ids, hashes), y haz el control positivo sobre ese mismo artefacto, no
   solo sobre el texto fuente: un registro de corridas que guarda ids de chunks, no textos, nunca va a coincidir con
   un nombre (aquí un chunk con un nombre y un DNI llegó al contexto del LLM en 7 de 8 corridas, y la búsqueda por
   texto en esos registros no encontró nada).
3. Enmascarar en el único punto por el que pasa cada chunk, antes de contar los tokens: regex para los números y una
   lista explícita por (documento, página) para los nombres, sin heurísticas. La lista guarda hashes, así que el repo
   nunca contiene los nombres. Marcadores: `[DNI]`, `[RUC 10]`, `[NOMBRE]`.
4. Agregar al reporte de chunks un chequeo que salga con exit 1 si queda algo, volver a partir en chunks, reindexar y
   verificar con una corrida que el contexto no cambia en las preguntas que nunca usaron esas páginas.

Aquí: dos ejemplos resueltos de guías oficiales traían el nombre de una persona con su DNI o su RUC 10 (2 chunks);
nada había llegado a git. Diseño: `docs/exp-pii-masking.md`.

## Evaluación

### El set de desarrollo

- `eval/dev-set.xlsx`: 18 preguntas escritas a mano y verificadas contra los PDF, congeladas el 2026-12-15
  (`verified` = `CONGELADO`). No cambia mientras corren los experimentos; si una pregunta resulta ambigua, se anota en la
  bitácora y se corrige solo en un set posterior.
- Mezcla de tipos: `guide`, `norm`, `table`, `table_ocr_expected_fail`, `calc`, `cross_doc`, `false_premise`, `partial`,
  `out_of_scope`. Las filas `out_of_scope` y `partial` comprueban que el sistema diga lo que las fuentes no cubren.
- Cada fila tiene su respuesta esperada, las fuentes esperadas (`;` entre fuentes, ` / ` entre alternativas), una cita de
  evidencia de máximo 2 líneas con documento y página, y los términos `must_say` / `must_not_say`. Detalle de las
  columnas: `eval/README.md`.
- Ningún ejemplo de un prompt del sistema puede salir de una respuesta esperada del set.
- Un set ciego, escrito aparte y nunca usado para ajustar, se corre una sola vez al final del proyecto. No se versiona.
- La bitácora y los mensajes de commit no describen el contenido del set ciego, solo su estado. El detalle de su
  redacción y verificación va en una nota sin versionar junto a él (aquí `data/blind-set-notes.md`).

### Una corrida

```bash
HF_HUB_OFFLINE=1 .venv/Scripts/python -m eval.run --label <nombre>
```

- Una pasada por las 18 preguntas con la configuración por defecto de `src/config.py`: temperatura 0, seed 42, un solo
  proceso. La corrida se detiene si un prompt llega al 90 % de `num_ctx`, antes de que el contexto se trunque.
- Salida: `eval/results/<fecha>_<HHMM>_<etiqueta>.xlsx` (versionado) y `eval/runs/<fecha>_<HHMM>_<etiqueta>.jsonl` (no
  versionado). La hoja `summary` registra modelos y revisiones, recuperación, LLM, chunking, sha256 del prompt y de los
  chunks, versiones de paquetes y el commit.

### Chequeos automáticos (ayudan a calificar, nunca son el veredicto)

| Chequeo | Qué mide |
|---|---|
| `retrieval_recall` | proporción de fuentes esperadas con un chunk en el contexto que vio el LLM |
| `citation_recall` | proporción de fuentes esperadas que la respuesta cita |
| `must_say` / `must_not_say` | términos clave presentes / ausentes, en la respuesta completa y solo en la parte del LLM |
| `coverage` | full / partial / none, frente a la cobertura que espera la fila (abstención) |
| tiempos, `prompt_tokens` | segundos de búsqueda y de generación, tamaño del prompt |

El comparador (`eval/compare.py`) ignora mayúsculas, tildes y espacios; acepta que un término termine dentro de una
palabra, y lee los numerales legales entre paréntesis con y sin la cifra. La consola imprime los chequeos por tipo y
en total.

### Calificación manual

- Una persona llena `Veredicto` (✅ correcta / ⚠️ parcial / ❌ incorrecta) y `Nota` en la hoja `results`. La cifra
  principal de una corrida es ese conteo, sobre 18.

### Comparar un experimento con una corrida calificada

- Una variable a la vez, detrás de un flag o argumento apagado por defecto.
- `--base <calificada.xlsx>` (alias `--compare`) marca cada fila cuya respuesta completa difiere de la corrida
  calificada (`cambió vs <nombre>`) y copia el veredicto y la nota en las filas sin cambio. Solo se califican las filas
  que cambiaron.
- `python -m eval.show_changed --label <nombre> [--always <ids>]` imprime esas filas para calificarlas: el veredicto y
  la nota de la base, si el contexto fue el mismo que en la base (según `eval/runs/*.jsonl`), la pregunta, la respuesta
  esperada y las respuestas nueva y de la base completas. `--always` agrega filas a vigilar aunque no hayan cambiado.
- **Piso de ruido:** la corrida por defecto, repetida con la misma configuración, cambió 0 de 18 respuestas
  (2026-12-15). Por eso un cambio en una respuesta viene del cambio que se prueba, no de la variación del LLM. Hay que
  repetir la medida si cambian el modelo, Ollama o el hardware.
- La persona decide la adopción según las calificaciones. La decisión, con las cifras de las opciones adoptadas y
  descartadas, va a `docs/bitacora.md`, y el default de `src/config.py` cambia solo después.

### Diagnosticar una fila fallida

Hay que encontrar la capa antes de tocar el prompt:
- extracción/chunking: la respuesta no está en ningún chunk, o está rota;
- recuperación densa: el chunk no está entre los 50 candidatos;
- reranking: es candidato, pero no llega al top-k;
- generación: llegó al LLM y la respuesta igual está mal.

`scripts.diagnose_retrieval` da el puesto de cada fuente esperada en cada etapa; `scripts.simulate_retrieval` prueba
variantes de recuperación sin el LLM.

### Medir un cambio de recuperación antes de correr el LLM

- Un cambio de recuperación se mide primero sin generar respuestas. `scripts.diagnose_retrieval` da el puesto de cada
  fuente esperada antes y después (denso → reranker o fusión → ¿llega al contexto?), incluidas las filas ya calificadas
  como correctas. La corrida con el LLM se hace solo si el criterio de adopción se cumple en recuperación.
- Hay que igualar los efectos secundarios antes de comparar: activar el cambio no debe cambiar nada más (por ejemplo,
  los chunks extra de la selección deben ser los mismos con y sin variantes de la pregunta). Un test comprueba que, con
  el cambio apagado, el resultado es exactamente el anterior.
- El parámetro se fija antes de medir (por ejemplo, el peso de la pregunta original en la fusión) y no se prueban otros
  valores sobre el mismo set: si falla, se descarta.

### Lecciones

- Primero la capa: de las 7 filas fallidas del 2026-12-15, 4 las perdió el reranker, 2 fueron de generación con la
  fuente en el contexto y 1 de extracción. Un prompt no arregla un chunk que nunca llegó al modelo.
- Perder la fuente esperada no implica una respuesta incorrecta (la Q5 es correcta sin ella). El criterio de
  recuperación es más estricto que el veredicto.
- Reescribir la pregunta tradujo el vocabulario del dueño de pyme al de la norma (fuentes esperadas en el contexto:
  11 → 15 de 19), pero fusionar varias listas hizo perder la fuente de una fila correcta. Se descartó por la fusión, no
  por la traducción.
- Dos corridas idénticas pueden diferir porque el índice denso aproximado (HNSW) devuelve otro top-50 en otro proceso;
  el reranker fue determinista con los mismos candidatos. Hay que medir cada etapa en procesos separados antes de
  culpar a una, y con un corpus pequeño conviene la búsqueda densa exacta (un producto de matrices de 297 chunks).

- Registra la versión del runtime, no solo la del modelo. Ollama se actualizó solo entre dos corridas y cambiaron 8 de 18
  respuestas con el mismo digest del modelo y el mismo contexto. Ahora las actualizaciones automáticas están apagadas y cada
  corrida registra la versión.
- Un arreglo correcto puede bajar el puntaje. Separar las llamadas a notas de las celdas costó una fila y se adoptó, porque el
  texto que reemplazaba estaba mal. También pasa lo contrario: una fila mejoró con un arreglo que no tenía nada que ver.
- Para cuando los cambios solo barajan respuestas. Tres reglas del prompt cambiaron 10, 11 y 12 de 18 respuestas y ninguna se
  adoptó: otra más habría sido sobreajustar al set de desarrollo.

### Pasar un paso del modelo al código

Cuando el modelo tiene los datos y falla en la operación, no insistas con el prompt. Aquí tenía las dos tasas en el contexto
y omitía una. Los pasos (`src/calc.py`, diseño en `docs/exp-calc.md`):

1. Confirma que es un fallo de generación: los datos deben estar en el contexto.
2. Escribe un catálogo cerrado de cálculos, a partir de la norma y del set de desarrollo. Nunca del set ciego.
3. Cada parámetro apunta al chunk que lo dice, y un chequeo falla si ese chunk deja de decirlo.
4. Si no hay coincidencia, el prompt es igual al anterior byte a byte. Así solo pueden cambiar las filas objetivo.

### La corrida ciega

1. Escribe primero el plan y haz que lo aprueben: qué se congela (commit, sha256 de chunks, prompt y set, digest del modelo,
   versión del runtime), las comprobaciones previas y el único motivo para repetirla, un fallo técnico.
2. Corre una sola vez. Califica con el mismo criterio que el set de desarrollo, leyendo la respuesta antes que los chequeos
   automáticos.
3. Publica los totales y la tabla por tipo, con sus advertencias: aquí el set se había leído para verificarlo y para diseñar
   el cálculo, así que no es del todo ciego.
4. Después no se cambia nada para mejorarla. Desde ese momento deja de ser ciego.

### Un set que se pueda publicar

El set ciego no se puede mostrar, y el de desarrollo favorece al sistema. Para el sitio se escribieron 22 preguntas nuevas
desde los PDF, sin consultar al sistema. `scripts/check_overlap.py` marca las que se parecen demasiado a otro set, y
`scripts/check_evidence.py` busca cada cita en su página. Se corrieron una vez, con el sistema congelado, y se publicó todo:
también los fallos. Se reporta aparte y nunca se suma a los otros.

### Prompts de trabajo (evaluación)

Prompts que guiaron esta fase, generalizados. Los campos a completar van entre `<ángulos>`.

**Diagnosticar las filas fallidas de una corrida calificada**

```
Diagnostica las filas <incorrectas> y <parciales> de la última corrida calificada <archivo de resultados>. Para cada una:
- ¿la fuente esperada estaba en los <N> candidatos densos? ¿en los top-<k> tras el reranker? ¿dentro del contexto que
  vio el modelo?
- clasifícala: falla de extracción/chunking, de recuperación, de reranking o de generación;
- muestra el chunk que debía salir y el que salió en su lugar.
Entrégame una tabla id | tipo | dónde falla | evidencia | hipótesis de arreglo. No arregles nada todavía.
Luego propón un experimento, el que ataque más fallas, con su criterio de adopción escrito antes de ver resultados,
y regístralo.
```

**Correr un experimento contra una corrida calificada**

```
Experimento <nombre>. Condiciones:
1. Un solo cambio: <cambio>, con su valor fijado ahora; si no pasa, se descarta, no se ajusta.
2. Todo lo demás igual (<prompt, selección, k, topes>); un test muestra que apagado da el resultado de hoy.
3. Criterio de adopción, sin cambios: <al menos N de las filas objetivo mejoran>, <ninguna fila correcta pierde su
   fuente>, <las fuera de alcance siguen correctas>.
4. Reporta la tabla antes/después de cada fuente esperada, incluidas las filas calificadas como correctas.
5. Si pasa en recuperación, corre el LLM con --label <nombre> --compare <corrida calificada>; califico yo solo las
   filas que cambian.
6. Si no pasa, regístralo como descartado con su causa, y propón el siguiente experimento sin implementarlo.
```

**Planificar una corrida única que no se puede repetir**

```
Escribe el plan de la corrida <ciega/de demo>. No corras nada todavía. Incluye:
1. Qué se congela, con su versión o sha256: código, chunks, prompt, set de preguntas, modelos, runtime.
2. Las comprobaciones previas; si una falla, no se corre.
3. El único motivo para repetirla: un fallo técnico, anotado. Nunca el contenido de una respuesta.
4. Cómo se califica y qué se publica. No cites las preguntas en el plan.
Espera mi aprobación y, después de las comprobaciones, mi visto bueno para correr.
```

## Publicación

### El sitio

- **Estático, con respuestas pregeneradas.** El sistema necesita una GPU; el sitio, no. Un aviso fijo dice que no se pueden
  hacer preguntas propias.
- **El sitio no escribe cifras.** `scripts/export_web.py` las toma de los Excel calificados, sin el LLM, así que cada
  veredicto es de ese texto exacto. El build falla si los datos no cuadran.
- **Decide qué se puede mostrar antes de exportar.** Las normas van completas; las guías, en extractos de hasta 300
  caracteres con enlace al PDF oficial. En este paso apareció un nombre en texto corrido: vuelve a buscar datos personales en
  lo que se publica.
- **Muestra primero los fallos.** La pregunta del sitio es dónde se pierde la respuesta, y cada fallo lleva su capa.
- **Identidad propia.** Reutilizar el estilo del proyecto anterior lo hacía parecer una copia. Lo que lo distinguió fue
  dibujar el objeto real: el escaneado, las cajas del OCR y la respuesta equivocada a la que llevan.

### Desplegar

`pnpm dlx vercel --prod` desde `web/`. El plan Hobby no despliega repos privados de una organización, así que el repo no está
conectado y un merge no actualiza el sitio. Después, revisa la dirección pública: páginas, imagen al compartir, móvil y los
dos temas.

### Las imágenes del README

`.venv/Scripts/python -m scripts.readme_images` las dibuja desde `web/data/`, en dos idiomas y dos temas. Un test falla si ya
no coinciden con los datos. Córrelo después de cada export.
