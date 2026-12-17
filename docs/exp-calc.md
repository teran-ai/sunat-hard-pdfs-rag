# Diseño: cálculo por código para las preguntas de cálculo (propuesta, sin implementar)

Escrito el 2026-12-17 (pendiente #2 de la bitácora 16/12 (17)). Referencia vigente: mask-p27 (✅ 11 · ⚠️ 2 · ❌ 5).
Este documento no reproduce texto de los documentos ni del set ciego: del set ciego solo da el número de pregunta,
su tipo y la forma de los datos.

## Por qué

- **La Q4 (calc) es ⚠️ en todas las corridas:** omite el tramo del 29,5 % y dice que los documentos no traen el valor
  de la UIT. Pero en mask-p27 su contexto trae las dos cosas: la escala (`dl1269-0007`, que además cita) y la UIT de
  2025 (Cartilla p. 3). **Es un fallo de generación:** el LLM tiene los datos y no hace la cuenta.
- **La Q2 y la Q16 (cross_doc) omiten el mismo tramo, pero por otra causa:** su contexto no trae ni el 29,5 % ni la
  UIT. **Es un fallo de recuperación:** el chunk de la escala no llega al LLM.
- Mismo síntoma, dos causas. El cálculo por código resuelve la primera. La segunda solo se resuelve si el mismo
  mecanismo agrega al contexto la fuente de la escala (ver «Fase 2»).

## Qué preguntas son de cálculo y qué datos necesitan

### Dev-set

| Pregunta | Tipo | Cálculo | Datos | De dónde salen | ¿Llegan hoy al contexto? |
|---|---|---|---|---|---|
| Q4 | calc | impuesto anual del RMT sobre una renta neta: 10 % hasta 15 UIT + 29,5 % del exceso | renta neta | la pregunta | — |
| | | | UIT 2025 | Cartilla p. 3 | sí |
| | | | tasas y tramo (10 %, 29,5 %, 15 UIT) | D. Leg. 1269 art. 5 (`dl1269-0007`) | sí, y lo cita |
| Q2 | cross_doc | ninguno: pide las tasas, sin monto | tasas y tramo; 1 % mensual | D. Leg. 1269 art. 5 y 6; Carpeta p. 3 | no (ni el 29,5 % ni la UIT) |
| Q16 | cross_doc | ninguno: pide el porcentaje | tasas y tramo | D. Leg. 1269 art. 5; Carpeta p. 3 | no |

Las otras 15 preguntas no piden ningún cálculo.

### Set ciego (solo número, tipo y forma de los datos)

| Pregunta | Tipo | Forma del cálculo | Datos |
|---|---|---|---|
| B6 | calc | un porcentaje de un monto, con un tope expresado en UIT | el monto, de la pregunta; el porcentaje y el tope, de un mismo chunk de la Cartilla; la UIT |
| B7 | guide | un porcentaje de la RMV, por día | el porcentaje y la RMV, en páginas distintas de la Cartilla |
| B12 | guide | una conversión de UIT a soles | la cantidad de UIT y la UIT; el monto en soles no está escrito en el corpus |

**Riesgo de contaminación:** esta tabla se armó leyendo el set ciego. Para no ajustar el diseño a él, el catálogo de
cálculos se define solo con el dev-set y con la norma central del RMT (ver «Catálogo»), no con estas tres preguntas.
El set ciego medirá después si el mecanismo generaliza o si cae, sin daño, al flujo actual.

## Dónde va el cálculo

### A. Antes del LLM, determinista (recomendada)

1. Un detector por reglas decide si la pregunta pide un cálculo del catálogo y extrae el monto de la pregunta.
2. El cálculo se hace en código, con parámetros versionados que llevan su fuente (documento, página y chunk).
3. El resultado entra en el prompt como un bloque «Cálculo hecho por código», con sus pasos y sus citas en el mismo
   formato que el contexto. Los chunks fuente de los parámetros se agregan al contexto si no están, para que las
   citas se resuelvan.
4. El LLM redacta la respuesta usando esas cifras.

### B. Como herramienta (tool calling)

`gemma4:26b` declara la capacidad `tools` (`ollama show`), y `/api/chat` acepta `tools` y devuelve `tool_calls`. El
LLM decidiría cuándo llamar, por ejemplo, a `impuesto_anual_rmt(renta_neta)`, y con qué argumentos.

### Comparación

| | A. Antes del LLM | B. Herramienta |
|---|---|---|
| ¿Quién decide si se calcula? | reglas, con tests | el LLM, en cada corrida |
| ¿Quién extrae el monto? | regex, con tests | el LLM |
| Determinismo | total en el cálculo; la redacción sigue siendo del LLM | depende de que el LLM llame a la herramienta |
| Coste | igual que hoy | 2 llamadas al LLM en las preguntas que la usan |
| Preguntas sin cálculo | prompt idéntico al de hoy | prompt distinto en todas (lleva la definición de las herramientas) |
| Medición | una fila por cambio esperado | cualquier fila puede cambiar |

**Recomiendo A.** El fallo de la Q4 es justamente que el LLM no usa datos que ya tiene: dejarle a él la decisión de
llamar a una herramienta repite el mismo punto débil. Con A, las preguntas sin cálculo reciben exactamente el mismo
prompt que hoy, así que el experimento mide solo lo que cambia.

## Diseño propuesto (A)

### Catálogo (cerrado)

Solo cálculos de la norma central del RMT, que aparecen en el dev-set:

| Cálculo | Fórmula | Parámetros (fuente) |
|---|---|---|
| `impuesto_anual_rmt(renta_neta)` | 10 % de min(renta neta, 15 UIT) + 29,5 % de max(renta neta − 15 UIT, 0) | tasas y tramo: D. Leg. 1269 art. 5; UIT 2025: Cartilla p. 3 |
| `uit_a_soles(n)` | n × UIT | UIT 2025: Cartilla p. 3 |

- **Fuera del catálogo:** los límites de gastos deducibles (porcentajes con topes, movilidad por día). Se pueden
  agregar después, pero hacerlo ahora sería ajustar el diseño a B6 y B7.
- **Aritmética con `Decimal`**, redondeo a céntimos. Ejemplo con la Q4: 8 025 + 5 826,25 = 13 851,25.
- **Solo el ejercicio 2025:** es la única UIT que trae el corpus. Si la pregunta nombra otro año, no se calcula.

### Parámetros versionados y verificados

Una tabla en `src/calc.py`: valor, documento, página y chunk donde aparece. **Nuevo chequeo en `report_chunks`:** cada
valor debe aparecer en el texto de su chunk fuente. Si el corpus o el chunking cambian y el valor deja de estar ahí,
el chequeo falla.

### Detector (reglas, sin LLM)

- **Calcula** solo si la pregunta pide el impuesto anual (vocabulario de la norma: «impuesto anual», «renta anual»,
  «cuánto pago de impuesto»), da un monto en soles y dice que ese monto es **renta neta**.
- **No calcula** si el monto son ingresos o ventas: el impuesto se aplica sobre la renta neta, y de los ingresos no se
  puede deducir. En ese caso, el bloque dice que la escala se aplica a la renta neta, sin inventar la cifra.
- **No calcula** si falta el monto, si hay más de uno o si el año no es 2025.
- **Si no hay coincidencia, el flujo queda exactamente como hoy.**

### Prompt

- Un espacio `{calculo}` antes de `{contexto}` en `prompts/answer_es.txt`, vacío cuando no hay cálculo. Así, el prompt
  de las preguntas sin cálculo queda idéntico byte a byte.
- Una regla nueva, que solo aplica cuando el bloque existe: «Si hay un bloque de cálculo, usa sus cifras tal cual y
  cita sus fuentes».

### Chequeo posterior (solo medición)

Si se inyectó un bloque, se comprueba si la respuesta contiene el total. Va como chequeo nuevo en la hoja de la
corrida y no modifica la respuesta.

## Fases (un experimento a la vez)

1. **Fase 1, con monto:** `impuesto_anual_rmt`. **Solo puede cambiar la Q4.** Esperado: ⚠️ → ✅ (must_say «13 851»).
   Las otras 17 deben dar el mismo prompt y la misma respuesta.
2. **Fase 2, sin monto (aparte, después de calificar la fase 1):** para «¿cuánto pago al año?» sin monto, un bloque
   con la escala (sin cifra) y el chunk de la escala agregado al contexto. Ataca la causa de la Q2 y la Q16
   (recuperación). Solo pueden cambiar la Q2 y la Q16.

## Comprobaciones

- **Tests de `src/calc.py`** con montos inventados: renta neta bajo el tramo, justo en 15 UIT, sobre el tramo, cero y
  céntimos.
- **Tests del detector** con paráfrasis inventadas, escritas antes de correr nada: con monto de renta neta (calcula);
  con ingresos o ventas (no calcula); sin monto; con dos montos; con otro año; montos escritos como «S/ 100 000»,
  «100,000» o «S/100000».
- **Chequeo de parámetros en `report_chunks`.**
- **Corrida `--label calc-1 --compare` mask-p27:** `show_changed` debe mostrar solo la Q4. El set ciego no se corre en
  este experimento.

## Riesgos

- **Detector ajustado a la redacción de la Q4:** las reglas usan el vocabulario de la norma, y los tests llevan
  paráfrasis. El set ciego medirá la generalización al final.
- **El LLM contradice el bloque:** el chequeo posterior lo mide. Si pasa, la siguiente opción es responder con una
  plantilla, sin LLM, solo para las preguntas del catálogo. No se propone ahora.
- **Citas:** el bloque cita chunks que se agregan al contexto, así que `normalize_citations` los resuelve como
  cualquier otro.

## Decisiones que pido

1. A (antes del LLM) o B (herramienta).
2. El catálogo cerrado: escala del RMT y UIT a soles, sin límites de gastos.
3. Fase 1 sola (solo la Q4) y la fase 2 después, como experimento aparte.
4. El espacio `{calculo}` y la regla nueva en el prompt, que solo aplica cuando hay bloque.
