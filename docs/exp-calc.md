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

**Actualización (17/12, tras la fase 2a):** los parámetros ya no se fijan por `chunk_id` sino por referencia
(`Cartilla 2025 p. 3`, `DL 1269 art. 5`) más el patrón del valor, como las fuentes de la fase 2a. El chequeo falla si
una referencia resuelve a ningún chunk con el valor o a más de uno.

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

## Fase 2: preguntas sin monto (fase 2a aprobada)

Escrito el 2026-12-17, con la fase 1 adoptada (calc-phase1: ✅ 12 · ⚠️ 1 · ❌ 5). Aprobada la fase 2a con las 4
decisiones, con las fuentes fijadas por referencia y no por `chunk_id`.

### Por qué no llega hoy la escala a la Q2 ni a la Q16

Puesto de cada chunk en cada etapa (búsqueda densa exacta sobre 297 chunks → 50 candidatos → reranker → top-10 con
tope de 4 por documento y hasta 2 extras). «Rerank /297» es el puesto que tendría si el reranker viera todos los
chunks, no solo los 50 candidatos.

| Pregunta | Chunk | Qué trae | Denso /297 | Rerank /50 | Rerank /297 | En el contexto |
|---|---|---|---|---|---|---|
| Q2 | `dl1269-0007` | escala anual (art. 5) | 21 | 34 | 72 | no |
| Q2 | `carpeta-rmt-0006` | tabla de la escala anual | 32 | 38 | 86 | no |
| Q2 | `carpeta-rmt-0005` | tabla de los pagos mensuales (1 %) | 38 | 24 | 47 | no |
| Q2 | `dl1269-0008` | pagos a cuenta (art. 6) | 8 | 13 | 17 | no |
| Q2 | `cartilla-2025-0001` | UIT 2025 | 96 | — | 132 | no |
| Q16 | `dl1269-0007` | escala anual (art. 5) | 42 | 37 | 87 | no |
| Q16 | `carpeta-rmt-0006` | tabla de la escala anual | 21 | 38 | 88 | no |
| Q16 | `carpeta-rmt-0005` | tabla de los pagos mensuales | 40 | 41 | 100 | no |
| Q16 | `cartilla-2025-0001` | UIT 2025 | 153 | — | 198 | no |

- **Las fuentes de la escala sí entran a los 50 candidatos** (puesto denso 21 a 42); **es el reranker el que las deja
  fuera** (puestos 24 a 41 de 50, y el top-10 se corta en 10).
- **Ampliar los candidatos no lo arregla:** con los 297 chunks, el reranker las pone aún más abajo (47 a 100).
- **Con otros ajustes de la búsqueda tampoco.** El reescritor de consultas ya se probó y se descartó (bitácora 16/12
  (2) y (5)): tradujo el vocabulario, pero hizo perder la fuente de la Q12.
- **La UIT nunca es candidata** en estas dos preguntas: no hablan de la UIT.
- **El contexto final** se llena con chunks sobre suspensión de pagos, regímenes, plazos y libros: temas vecinos que
  el reranker prefiere a una tabla corta de tasas.

### Qué es y qué no es

**Esto es fijar las fuentes del dato central, no una mejora de la recuperación.** Para un tipo de pregunta reconocido
por reglas, el sistema pone en el contexto las fuentes de las tasas, pase lo que pase en la búsqueda. La búsqueda y el
reranker no cambian, y las preguntas que el detector no reconoce siguen igual. **La solución general sigue siendo el
enriquecimiento de chunks** (pendiente #5 de la bitácora 16/12 (17)): que una tabla corta de tasas lleve el
vocabulario con el que se pregunta por ella.

### Propuesta: el mismo mecanismo que la fase 1, sin cálculo

Un detector por reglas reconoce las preguntas por **cuánto se paga o qué tasa/porcentaje se paga** en el RMT, **sin
monto**, y agrega al contexto, si no están, los chunks fuente de las tasas. No hay cuenta que hacer.

Las fuentes se fijan **por referencia**, como las fuentes esperadas del dev-set, y no por `chunk_id`. Cada una lleva
el patrón del dato que debe traer, para elegir entre los chunks de esa referencia el que lo trae:

| Qué se agrega | Referencia | Dato que debe traer | Hoy resuelve a | Para qué |
|---|---|---|---|---|
| Tabla de la escala anual (10 % hasta 15 UIT, 29,5 % el exceso) | `Carpeta RMT p. 3` | «Hasta 15 UIT \| 10%» | `carpeta-rmt-0006` (111 tokens) | lo que falta en Q2 y Q16 |
| Artículo de la escala | `DL 1269 art. 5` | «Hasta 15 UIT \| 10%» | `dl1269-0007` | fuente normativa |
| Tabla de los pagos mensuales (1 % hasta 300 UIT; coeficiente o 1,5 %) | `Carpeta RMT p. 3` | «Hasta 300 UIT \| 1%» | `carpeta-rmt-0005` (117 tokens) | lo mensual de la Q2 |

- **Resolución:** la misma de las fuentes esperadas (`find`, que pasa de `eval/compare.py` a `src/refs.py` para que
  `src/` no dependa de `eval/`), sobre los chunks del índice. De los chunks de la referencia se toma el que trae el
  dato.
- **`report_chunks` falla** si una referencia resuelve a ningún chunk con su dato, o a más de uno. Si el chunking
  cambia y el dato pasa a otro chunk, la fuente lo sigue; si el dato desaparece o queda ambiguo, falla.
- **Los parámetros de la fase 1** pasaron después también a referencias, en un cambio aparte (ver arriba).

- **Solo chunks, sin bloque (fase 2a).** El diagnóstico es de recuperación: falta el dato, no la cuenta. Se prueba
  primero solo eso, una variable a la vez. Si con los chunks en el contexto la respuesta sigue omitiendo el 29,5 %,
  la fase 2b agrega un bloque con las tasas, como en la fase 1.
- **La UIT no se agrega:** sin monto, la respuesta esperada da las tasas en UIT y no necesita convertirlas a soles.
- **Prioridad:** si se activa la fase 1 (hay monto de renta neta), la fase 2 no se activa. Así la Q4 no cambia.
- **Los chunks se agregan al final del contexto**, igual que en la fase 1, con su CITA normal.

### Detector de la fase 2 (reglas, sin LLM)

- **Se activa si** la pregunta pregunta cuánto se paga o qué porcentaje o tasa se paga («cuánto pago», «cuánto se
  paga», «qué %», «qué porcentaje», «qué tasa»), en relación con la SUNAT, el impuesto o la renta, y **no trae monto**.
- **No se activa** con un monto, con otro régimen nombrado, ni con preguntas de plazos, libros, suspensión o cambio de
  régimen.
- **Activación esperada en el dev-set: solo Q2 y Q16.** Se verifica antes de correr el LLM, como en la fase 1. En
  particular, **no la Q3** («¿cambia lo que pago cada mes?»), que ya es ✅ y no pregunta por una tasa.
- **En el set ciego:** se informa en cuáles se activaría, sin correrlo.

### Ampliación del catálogo que pido aprobar

La fase 1 aprobó un catálogo de escala anual y UIT. La tabla de los **pagos mensuales** (`carpeta-rmt-0005`) es
nueva: la necesita la Q2, que pide lo mensual y lo anual. Sin ella, la Q2 recibiría solo la mitad de lo que pide.

### Comprobaciones y corrida

- **Tests del detector** con paráfrasis inventadas: dentro (tasas sin monto) y fuera (con monto, plazos, libros,
  suspensión, «¿cambia lo que pago…?»).
- **Las referencias se verifican en `report_chunks`:** cada una debe resolver a exactamente un chunk con su dato.
- **Antes de correr el LLM:** en qué preguntas del dev-set se activa el detector (deben ser solo Q2 y Q16; ni la Q3
  ni la Q4) y en cuáles del set ciego se activaría, sin correrlo.
- **Corrida `--label calc-phase2a --compare` calc-phase1:** solo pueden cambiar la Q2 y la Q16, y las otras 16 deben
  dar el mismo sha256 de prompt.
- **Límite conocido:** la Q16 también espera el IGV (18 %), que esta fase no agrega. En el mejor caso, la Q16 queda
  con la escala y sin el IGV.

### Riesgos

- **Es una ruta fija, no una mejora de la búsqueda:** solo ayuda a preguntas que el detector reconoce. El set ciego
  medirá si generaliza.
- **El detector puede ajustarse demasiado a la redacción de Q2 y Q16:** se mitiga con paráfrasis en los tests y con
  la activación sobre el set ciego.
- **Más contexto en esas dos preguntas** (unos 230 a 500 tokens): lejos del límite de `num_ctx`.

### Decisiones que pido (fase 2)

1. Fase 2a: solo agregar los chunks, sin bloque; el bloque queda para una 2b si hace falta.
2. Ampliar el catálogo con la tabla de los pagos mensuales (`carpeta-rmt-0005`).
3. No agregar la UIT en las preguntas sin monto.
4. Que la Q16 quede sin el IGV en esta fase.
