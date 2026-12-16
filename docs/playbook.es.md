# Playbook

[English version](playbook.md)

Cómo se trabaja en este RAG, paso a paso, y los prompts de trabajo que guiaron cada fase, generalizados para poder
reutilizarlos en otro RAG. La bitácora de lo hecho y decidido, con las cifras, está en `docs/bitacora.md`.

## Ingesta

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
