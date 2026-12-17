# Diseño: regla 3 del prompt, cuándo decir «Los documentos no cubren esta pregunta»

Escrito el 2026-12-17, antes de correr el LLM. Referencia: definition-terms (✅ 12 · ⚠️ 3 · ❌ 3), prompt
`prompts/answer_es.txt` sha256 `60d402780f4f`. Variante aprobada por Carlos el mismo día, con el criterio ampliado: el objetivo principal pasa a ser la Q7.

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

Cambia solo la regla 3; el resto del prompt queda idéntico. Está en `prompts/answer_es_rule3.txt`.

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

## Las perturbaciones neutras

Dos por pregunta. Cambian solo llamadas a notas que aparecen una vez en el prompt; el resto queda idéntico byte a byte.
Ninguna se ha corrido con los chunks de definition-terms.

| Pregunta | Dónde | Sin perturbar | P1 | P2 |
|---|---|---|---|---|
| Q16 | encabezado de la tabla de multas, `carpeta-rmt-0023` | `Descripción[^18.4]` | `Descripción4` | `Descripción` |
| Q7 | título de `cartilla-2025-0150` | `RENTA[^63.1][^63.2][^63.3]` | `RENTA123` | `RENTA` |

En la Q7 no se usa la llamada de `carpeta-rmt-0002`, porque ese chunk también es fuente esperada.

| sha256 del prompt | Sin perturbar | P1 | P2 |
|---|---|---|---|
| Q16, regla actual | `2d69fc402a08` | `ecafae70f288` | `36e3617eb6c8` |
| Q16, variante | `d7557a2c08fb` | `9d9580c7d22b` | `1db92905b39f` |
| Q7, variante | `31b29a8d382d` | `caa4851b4823` | `2cbecfb3c196` |

## Criterio (ampliado por Carlos y fijado antes de correr)

1. **Control, primero:** P1 y P2 de la Q16 con la regla actual. Si responde con las tasas en las dos, la Q16 deja de ser
   objetivo. Si falla en alguna, sigue siendo objetivo secundario: con la variante debe dar las tasas (10 % y 29,5 %) en
   la corrida, en P1 y en P2.
2. **Objetivo principal, la Q7:** se negó en 16 de 17 corridas con su fuente en el contexto (`dl1269-0002`, puesto 2 del
   reranker). Éxito si deja de negarse y responde con su fuente, y la Q16 no empeora.
3. **Estabilidad de la Q7:** si responde en la corrida, debe responder también en P1 y en P2 con la variante.
4. **Veto (a):** la Q14, la Q15 o la Q18 deja de negarse, o inventa.
5. **Veto (b):** alguna de las 12 ✅ empeora, según la calificación de Carlos.

La variante se acepta solo si cumple todo y no hay ningún veto. Si no, se descarta y sigue la regla actual. No se prueba
una segunda redacción en este experimento.

## Pasos

1. El control de la Q16 (2 llamadas al LLM, regla actual).
2. `eval.run --label rule3 --prompt prompts/answer_es_rule3.txt --compare` contra
   `eval/results/2026-12-17_1210_definition-terms.xlsx`, con Ollama 0.40.23. Mismo contexto en las 18.
3. Si la Q7 responde, sus P1 y P2 con la variante. Las de la Q16, solo si sigue siendo objetivo.
4. Carlos califica las filas que cambian; la decisión sale del criterio. El default no cambia sin su aprobación.

## Resultado

| Punto del criterio | Resultado |
|---|---|
| 1. Control: Q16 con la regla actual | da las tasas en P1 y en P2: deja de ser objetivo |
| 2. Objetivo: la Q7 deja de negarse | **no:** misma negativa, palabra por palabra |
| 3. Estabilidad de la Q7 | no se corre: la Q7 no respondió |
| 4. Veto (a): Q14, Q15 y Q18 | no se activa: las tres se niegan igual |
| 5. Veto (b): alguna ✅ empeora | sin calificar: descartado por su objetivo |

**La variante no cumple el objetivo principal, así que se descarta** sea cual sea la calificación. Sigue la regla actual.
