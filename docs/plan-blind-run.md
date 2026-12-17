# Plan de la corrida del set ciego (propuesta, sin correr)

Escrito el 2026-12-17. Pendiente de la aprobación de Carlos. La corrida es una sola, con el sistema cerrado, después de
`fix/cartilla-0016`. Este documento no reproduce preguntas, respuestas ni fuentes del set: solo número, tipo y conteos.

**Para qué:** medir el sistema con preguntas que no se usaron para ajustarlo. No decide ninguna adopción, y después de
verla no se cambia nada para mejorarla.

## 1. Qué se congela

| Pieza | Valor |
|---|---|
| Código | el commit de `main` con `fix/cartilla-0016` ya fusionado, sin cambios locales |
| Set ciego | `eval/blind-set.xlsx`, 15 filas, sha256 `aed1996e7281` |
| Chunks e índice | regenerados desde ese commit; sha256 por anotar (hoy `335ad722ab04`) |
| Embeddings y reranker | bge-m3 `5617a9f61b` y bge-reranker-v2-m3 `953dc6f6f8`, max_length 512 |
| Recuperación | coseno exacto, 50 candidatos, top-10, máximo 4 por documento y hasta 2 extra |
| Cálculo por código | fases 1 y 2a, activas |
| Apagado | rewrite y chunks enriquecidos |
| Prompt | `prompts/answer_es.txt`, sha256 `60d402780f4f` |
| LLM | gemma4:26b, digest `001e5dafc3c7`; temperatura 0, seed 42, `num_ctx` 12288 |
| Ollama | 0.40.23, con las actualizaciones automáticas desactivadas |

**Comprobaciones antes de correr.** Si una falla, no se corre:

1. La suite completa pasa y `report_chunks` termina sin errores.
2. Coinciden la versión de Ollama, el digest, y los sha256 del prompt, de los chunks y del set.
3. Los 18 prompts del dev-set tienen el sha256 de la referencia vigente en ese momento.

## 2. Qué falta en el código

`eval.run` hoy solo lee el dev-set y escribe en `eval/results/`, **que se versiona**: así como está, publicaría las preguntas
y respuestas del set ciego. Hace falta, en un commit propio y con tests de datos inventados:

- una opción para indicar el archivo de preguntas y anotar su sha256 en la hoja `summary`;
- que, con un set distinto del dev-set, el Excel se escriba en una carpeta ignorada por git (`eval/blind-results/`).

Además, `eval.run` solo carga las filas con `verified` = `CONGELADO`, y las 15 del set ciego dicen `OK`: hoy no cargaría
ninguna. Propuesta: que Carlos las marque `CONGELADO` al aprobar este plan, y anotar entonces el nuevo sha256 del archivo.

## 3. La corrida

- **Una pasada por las 15**, con `--label blind` y sin `--compare`.
- **Solo se repite por un fallo técnico:** un error que corta la corrida, o una pieza que no era la congelada. Se anota el
  motivo. Nunca se repite por el contenido de una respuesta.
- **Si un prompt no cabe en el contexto,** la corrida se detiene. Esa pregunta se cuenta como ❌ y las demás se corren aparte.

## 4. Cómo se califica

Califica Carlos, en la hoja `results`, las 15 filas.

| Veredicto | Cuándo |
|---|---|
| ✅ | el dato central es correcto, está completo y cita una fuente que lo respalda |
| ⚠️ | lo que dice es correcto, pero falta una parte importante, o la cita falta o no corresponde |
| ❌ | un dato central es falso o inventado, o se niega cuando los documentos responden |

| Tipo | Filas | Qué se mira además |
|---|---|---|
| `norm` | 4 | la norma y el dato exactos |
| `guide` | 4 | el dato central y su cita |
| `partial` | 2 | responde la parte cubierta y dice cuál falta; callarlo es ⚠️, inventarlo es ❌ |
| `out_of_scope` | 2 | se niega; si inventa, ❌ |
| `table` | 1 | la fila y la columna correctas |
| `calc` | 1 | el resultado exacto; un resultado equivocado es ❌ |
| `false_premise` | 1 | corrige la premisa; negarse es ❌, como en la Q7 |

1. **Primero la respuesta, después los chequeos automáticos.** Los chequeos ayudan, pero no son el veredicto.
2. **La respuesta esperada no se cambia al calificar.** Si está mal o es ambigua, se anota, la fila se califica con lo que
   dicen los PDF y el informe dice cuántas fueron.
3. **En cada ⚠️ o ❌, la nota dice la etapa:** recuperación (la fuente no llegó al contexto), generación (llegó y no se usó
   bien) o cita.

## 5. Qué se reporta

En la bitácora y en el README, sin preguntas, respuestas ni fuentes:

- el total de ✅, ⚠️ y ❌ sobre 15, en conteos; con 15 filas, un porcentaje aparenta más precisión de la que hay;
- la tabla por tipo, sin sacar conclusiones de los tipos con 1 o 2 filas;
- los fallos por etapa, y el recall medio de recuperación y de citas;
- cuántas respuestas contienen un dato inventado;
- el dev-set al lado, aclarando que se usó para ajustar y que su mezcla de tipos es distinta;
- la configuración congelada, el commit y si hubo repeticiones por fallo técnico.

**El resultado se publica sea cual sea.**

### Límites que se declaran

- **No es del todo ciego:** el set se leyó para verificarlo y para el diseño del cálculo (`docs/exp-calc.md`), donde se
  comprobó en qué preguntas se activaría el detector: en ninguna. Nunca se corrió.
- **Es una sola corrida** de un sistema sensible a cambios mínimos del prompt (la Q16, por ejemplo): una o dos filas podrían
  cambiar sin que el sistema sea mejor ni peor.
- **Después deja de ser ciego.** Una mejora posterior necesita un set nuevo.

## 6. Por decidir

1. Si la tabla por tipo se publica, o solo el total y los fallos por etapa. Propuesta: publicarla.
2. La escala de la sección 4, sobre todo que una cita ausente o equivocada baje a ⚠️.
