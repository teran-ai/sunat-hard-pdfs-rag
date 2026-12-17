# Plan de la corrida del set ciego (aprobado, corrido)

Escrito el 2026-12-17. Aprobado por Carlos el mismo día. La corrida es una sola, con el sistema cerrado. Este documento no reproduce preguntas, respuestas ni fuentes del set: solo número, tipo y conteos.

**Para qué:** medir el sistema con preguntas que no se usaron para ajustarlo. No decide ninguna adopción, y después de
verla no se cambia nada para mejorarla.

## 1. Qué se congela

| Pieza | Valor |
|---|---|
| Código | el commit de `main` con este plan y el cambio de `eval.run` ya fusionados, sin cambios locales |
| Set ciego | `eval/blind-set.xlsx`, 15 filas marcadas `CONGELADO`; sha256 `8b7b3acf5532` |
| Chunks e índice | sha256 de los chunks `335ad722ab04`, los de definition-terms |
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
3. Los 18 prompts del dev-set tienen el sha256 de la referencia, definition-terms.

Después de las comprobaciones se avisa a Carlos, y se corre solo con su visto bueno.

## 2. Dónde quedan los resultados

`eval.run --questions eval/blind-set.xlsx` escribe el Excel en `eval/blind-results/` y el registro en `eval/runs/`. Git ignora
las dos carpetas, así que las preguntas y las respuestas no se publican. `eval/results/` queda solo para el dev-set.

## 3. La corrida

- **Una pasada por las 15**, con `--label blind --questions eval/blind-set.xlsx` y sin `--compare`.
- **Solo se repite por un fallo técnico:** un error que corta la corrida, o una pieza que no era la congelada. Se anota el
  motivo. Nunca se repite por el contenido de una respuesta.
- **Si un prompt no cabe en el contexto,** la corrida se detiene. Esa pregunta se cuenta como ❌ y las demás se corren aparte.

## 4. Cómo se califica

Califica Carlos las 15 filas, **con el mismo criterio que el dev-set**: ✅ correcta, ⚠️ parcial, ❌ incorrecta
(`docs/playbook.es.md`, «Calificación manual»). Como en el dev-set, negarse cuando los documentos responden es ❌.

**Las citas no cambian el veredicto.** Confirmado en las corridas calificadas del dev-set: en la referencia, la Q5 y la Q12
son ✅ con un recall de citas de 0, y pasa lo mismo en todas las corridas anteriores, con al menos una ✅ así en cada una. La
única nota que menciona la falta de cita, en la Q7 de answer-prompt (⚠️), señala también que falta el dato central.

Los errores de cita se anotan aparte, en la columna «Error de cita»: `sí` si la cita falta o no respalda lo que se afirma.
Se decide leyendo la fuente, no con el recall automático: un recall de 0 solo dice que no se citó la fuente esperada, y la
citada puede ser válida.

1. **Primero la respuesta, después los chequeos automáticos.** Los chequeos ayudan, pero no son el veredicto.
2. **La respuesta esperada no se cambia al calificar.** Si está mal o es ambigua, se anota y la fila se califica con lo que
   dicen los PDF.
3. **En cada ⚠️ o ❌, la nota dice la etapa:** recuperación (la fuente no llegó al contexto) o generación (llegó y no se usó
   bien). Es para uso propio y no se publica.

## 5. Qué se reporta

Solo los totales y la tabla por tipo, con n visible, en la bitácora y en el README. La hoja `summary` la calcula:

| Tipo | n | ✅ | ⚠️ | ❌ | Error de cita |
|---|---|---|---|---|---|
| calc | 1 | | | | |
| false_premise | 1 | | | | |
| guide | 4 | | | | |
| norm | 4 | | | | |
| out_of_scope | 2 | | | | |
| partial | 2 | | | | |
| table | 1 | | | | |
| **total** | **15** | | | | |

- **Conteos, no porcentajes:** con 15 filas, un porcentaje aparenta más precisión de la que hay. No se sacan conclusiones de
  los tipos con 1 o 2 filas.
- **El dev-set (✅ 12 · ⚠️ 3 · ❌ 3 de 18) al lado,** aclarando que se usó para ajustar y que su mezcla de tipos es distinta.
- **La configuración congelada, el commit y los límites de abajo.**
- **El resultado se publica sea cual sea.**

### Límites que se declaran

- **No es del todo ciego:** el set se leyó para verificarlo y para el diseño del cálculo (`docs/exp-calc.md`), donde se
  comprobó en qué preguntas se activaría el detector: en ninguna. Nunca se corrió.
- **Es una sola corrida** de un sistema sensible a cambios mínimos del prompt (la Q16, por ejemplo): una o dos filas podrían
  cambiar sin que el sistema sea mejor ni peor.
- **Después deja de ser ciego.** Una mejora posterior necesita un set nuevo.

## Resultado

Corrida única el 2026-12-17 a las 13:43 (`--label blind`, commit `5d1f8c9`), con las 9 comprobaciones previas en verde:
15 de 15 respuestas en 106,8 s, sin repeticiones. El prompt más largo usó 7 270 tokens. Calificación de Carlos.

| Tipo | n | ✅ | ⚠️ | ❌ | Error de cita |
|---|---|---|---|---|---|
| calc | 1 | 0 | 1 | 0 | 0 |
| false_premise | 1 | 1 | 0 | 0 | 0 |
| guide | 4 | 2 | 2 | 0 | 1 |
| norm | 4 | 3 | 0 | 1 | 0 |
| out_of_scope | 2 | 2 | 0 | 0 | 0 |
| partial | 2 | 0 | 1 | 1 | 0 |
| table | 1 | 1 | 0 | 0 | 0 |
| **total** | **15** | **9** | **4** | **2** | **1** |

| Set | n | ✅ | ⚠️ | ❌ |
|---|---|---|---|---|
| Set ciego | 15 | 9 | 4 | 2 |
| Dev-set (definition-terms), usado para ajustar y con otra mezcla de tipos | 18 | 12 | 3 | 3 |

**El fallo más grave, B3 (`norm`):** presenta como vigente un artículo derogado, aunque el fragmento que recibió trae la
derogación. Es un fallo de generación: el dato correcto estaba en el contexto y la respuesta afirma lo contrario.

Los límites de arriba se mantienen: el set no es del todo ciego, n es pequeño (los tipos con 1 o 2 filas no permiten
conclusiones) y es una sola corrida. Desde ahora el set deja de ser ciego.
