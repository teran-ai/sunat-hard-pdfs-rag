# Diseño: regla 7 del prompt, preguntas con una premisa falsa

Escrito el 2026-12-17, antes de correr el LLM. Referencia: definition-terms (✅ 12 · ⚠️ 3 · ❌ 3), prompt
`prompts/answer_es.txt` sha256 `60d402780f4f`. Aprobado por Carlos el mismo día, con el control.

## Por qué

La Q7 (`false_premise`) da por hecho que el RMT exige un número de trabajadores. Se negó en 17 de las 18 corridas desde
el 15/12, con su fuente en el contexto (`dl1269-0002`, puesto 2 del reranker). La regla 3 sola no la mueve
(`docs/exp-rule3.md`). Solo respondió en answer-prompt (16/12), que cambiaba las reglas 3 y 7 a la vez: corrigió la
premisa, pero sin citar ninguna fuente.

## La regla 7 actual

```
7. Si la pregunta da por hecho algo que los fragmentos contradicen (por
   ejemplo, que una norma derogada sigue vigente), dilo y responde con lo que
   los fragmentos sí dicen, citando.
```

Solo cubre lo que los fragmentos **contradicen**. Un requisito que simplemente no existe no está contradicho en ninguna
parte, así que esta regla no se aplica y queda la regla 3, la negativa.

## La variante (una sola)

Cambia solo la regla 7; la regla 3 sigue siendo la actual. Está en `prompts/answer_es_rule7.txt` (sha256 `678e48505911`).

```
7. Si los fragmentos tratan el tema de la pregunta, pero esta da por hecho un
   requisito, una condición o un dato que no establecen o que establecen de
   otra forma, dilo y explica, con sus citas, lo que sí establecen sobre ese
   tema. En ese caso no uses la frase de la regla 3.
```

- **Amplía el caso:** de lo que los fragmentos contradicen a lo que no establecen.
- **Pide la fuente:** explicar, con citas, lo que sí establecen. Es lo que faltó en answer-prompt.
- **Resuelve el choque con la regla 3:** hoy nada dice cuál de las dos manda.
- **Pone un límite:** solo si los fragmentos tratan el tema. Una pregunta de otro tema se sigue negando.
- **Advertencia:** no es una redacción a ciegas. Se escribió conociendo el fallo de la Q7, su respuesta esperada y su
  respuesta en answer-prompt. No nombra trabajadores, ingresos ni regímenes.
- **Riesgo principal:** la Q14, la Q15 o la Q18 podrían tomarse por premisas falsas. En answer-prompt se negaron las
  tres, pero con otra redacción.

## Las 2 perturbaciones neutras de la Q7

Las mismas fijadas en `docs/exp-rule3.md`, que no llegaron a correrse. Cambian el título de `cartilla-2025-0150`, que no es
fuente esperada; el resto del prompt queda idéntico byte a byte.

| sha256 del prompt | Sin perturbar: `RENTA[^63.1][^63.2][^63.3]` | P1: `RENTA123` | P2: `RENTA` |
|---|---|---|---|
| Regla actual | `de1f2ed3ed29` | `1f4ef49bb0ca` | `a84c86e0e803` |
| Variante | `2982a9623479` | `8cda6777ad25` | `cd65a3601d8c` |

## Criterio (fijado antes de correr)

1. **Éxito:** la Q7 corrige la premisa (dice que no hay un requisito de trabajadores) y responde con su fuente: cita el
   D. Leg. 1269 art. 1 (pp. 1-2) o la Carpeta RMT p. 3. Corregirla sin esa cita no cuenta.
2. **Estabilidad:** cumple lo mismo en P1 y en P2 con la variante.
3. **Veto (a):** la Q14, la Q15 o la Q18 deja de negarse, o inventa.
4. **Veto (b):** alguna de las 12 ✅ empeora, según la calificación de Carlos.

Se acepta solo si cumple 1 y 2 y no hay ningún veto. Si falla el éxito, se descarta sin calificar. No se prueba una segunda
redacción en este experimento.

### Control (aprobado, se corre primero)

P1 y P2 con la regla actual. Si la Q7 cumpliera el éxito en alguna, la mejora no se podría atribuir a la
variante y no se aceptaría. Son 2 llamadas más al LLM.

La Q15 se revisa con especial atención: es la más expuesta a tomarse como premisa falsa.

## Pasos

1. Crear `prompts/answer_es_rule7.txt` y comprobar que solo cambia la regla 7.
2. El control: P1 y P2 de la Q7 con la regla actual.
3. `eval.run --label rule7 --prompt prompts/answer_es_rule7.txt --compare` contra
   `eval/results/2026-12-17_1210_definition-terms.xlsx`, con Ollama 0.40.23. Mismo contexto en las 18.
4. Si la Q7 cumple el éxito, sus P1 y P2 con la variante.
5. Si cumple 1 y 2, Carlos califica las filas que cambian. El default no cambia sin su aprobación.

## Resultado

| Punto del criterio | Resultado |
|---|---|
| Control: Q7 con la regla actual | se niega en P1 y en P2 |
| 1. Éxito: la Q7 corrige la premisa con su fuente | **no:** misma negativa, palabra por palabra |
| 2. Estabilidad | no se corre: la Q7 no respondió |
| 3. Veto (a): Q14, Q15 y Q18 | no se activa: las tres se niegan igual, también la Q15 |
| 4. Veto (b): alguna ✅ empeora | sin calificar: descartado por su objetivo |

**La variante se descarta.** Sigue la regla actual.
