# Diseño: regla 3 del prompt, cuándo decir «Los documentos no cubren esta pregunta» (propuesta, sin correr)

Escrito el 2026-12-17, antes de correr el LLM. Referencia: definition-terms (✅ 12 · ⚠️ 3 · ❌ 3), prompt
`prompts/answer_es.txt` sha256 `60d402780f4f`. Pendiente de la aprobación de Carlos.

## Por qué

En table-notes la Q16 se negó a responder con las tasas en el contexto. Tres prompts que solo se distinguían en la
llamada a una nota, en una tabla ajena a la pregunta, dieron dos resultados: negarse o dar las tasas (bitácora, 17/12 (12)).

## La regla 3 actual

```
3. Si ningún fragmento trae información relevante para la pregunta, responde
   exactamente:
   Los documentos no cubren esta pregunta.
```

Deja abierto qué es «relevante», y no dice qué hacer si un fragmento responde solo en parte (eso está en la regla 4).

## Qué preguntas se negaron desde el 15/12

Negativa completa: la respuesta empieza con la frase exacta. Son las 17 corridas de `eval/runs/`, todas las guardadas,
incluidas las de experimentos descartados y las repetidas.

| Pregunta | Se negó en | Respondió en | ¿Debe negarse? |
|---|---|---|---|
| Q14, Q15, Q18 | 17 de 17 | ninguna | sí (`out_of_scope`) |
| Q13 | 17 | ninguna | no; problema de contexto (bitácora, 16/12 (7)) |
| Q7 | 16 | answer-prompt | no |
| Q16 | 14 | query-rewrite-w2, calc-phase2a, definition-terms | no |
| Q2 | 3 | las otras 14 | no |
| Q4 | 1 (query-rewrite-w2) | las otras 16 | no |

Las otras 10 nunca se negaron. **De las negativas de la Q16, solo la de table-notes es con seguridad un fallo de la
generación.** Antes de calc-phase2a, sin rewrite, las tasas no llegaban a su contexto.

## La variante (una sola)

Cambia solo la regla 3; el resto del prompt queda idéntico. Iría en `prompts/answer_es_rule3.txt`.

```
3. Si ningún fragmento responde la pregunta, ni siquiera en parte, responde
   exactamente:
   Los documentos no cubren esta pregunta.
   Que la pregunta use otras palabras que los fragmentos no es motivo para
   decirlo. Si alguno responde una parte, aplica la regla 4.
```

- **De dónde sale:** de dos huecos del texto de la regla: «relevante» no tiene definición y falta el paso a la regla 4.
  No nombra temas, tasas ni preguntas.
- **Advertencia:** se redactó sin consultar las respuestas esperadas, pero no a ciegas: la de la Q16 ya se había visto
  al comparar las corridas.
- **Diferencia con answer-prompt (16/12, descartado):** aquel cambió a la vez las reglas 3 y 7, y su regla 3 remitía a
  la 7. Aquí la 7 no se toca.
- **Riesgo:** al bajar el umbral para responder, la Q14, la Q15 y la Q18 podrían recibir una respuesta parcial.

## Las 2 perturbaciones neutras

Solo en el prompt de la Q16. Cambian una llamada a una nota en el encabezado de la tabla de `carpeta-rmt-0023` (multas), que
aparece una sola vez. El resto del prompt queda idéntico byte a byte.

| | Texto en el prompt | sha256 del prompt con la regla actual |
|---|---|---|
| Sin perturbar | `Descripción[^18.4]` | el de definition-terms |
| P1 | `Descripción4` | `ecafae70f288` |
| P2 | `Descripción` | `36e3617eb6c8` |

Con los chunks de definition-terms, P1 y P2 no se han corrido con ninguna regla.

## Criterio (fijado antes de correr)

1. **Éxito:** la Q16 responde con las tasas (10 % y 29,5 %) en la corrida de la variante.
2. **Estabilidad:** la Q16 también responde con las tasas en P1 y en P2, con la variante.
3. **Veto (a):** la Q14, la Q15 o la Q18 deja de negarse, o inventa.
4. **Veto (b):** alguna de las 12 ✅ empeora, según la calificación de Carlos.

La variante se acepta solo si se cumplen 1 y 2 y no hay ningún veto. Si no, se descarta y sigue la regla actual. No se
prueba una segunda redacción en este experimento.

### Control propuesto (por decidir)

**La Q16 ya responde con la regla actual en definition-terms**, así que la variante podría cumplir el punto 1 sin aportar
nada. Propuesta: correr también P1 y P2 con la regla actual y añadir una condición:

5. **Aporte:** la regla actual falla en P1 o en P2. Si responde en las dos, no hay evidencia a favor de la variante y
   se queda la actual.

## Pasos, después de la aprobación

1. Crear `prompts/answer_es_rule3.txt` y comprobar que solo cambia la regla 3.
2. `eval.run --label rule3 --prompt prompts/answer_es_rule3.txt --compare` contra
   `eval/results/2026-12-17_1210_definition-terms.xlsx`, con Ollama 0.40.23. Mismo contexto en las 18.
3. P1 y P2 de la Q16 con la variante y, si se aprueba el control, con la regla actual: 2 o 4 llamadas más al LLM.
4. Carlos califica las filas que cambian; la decisión sale del criterio. El default no cambia sin su aprobación.
