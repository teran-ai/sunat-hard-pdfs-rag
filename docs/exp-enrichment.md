# exp/chunk-enrichment: descartado en recuperación (17/12)

**Resultado:** no cumple el criterio fijado antes de medir. 0 de 4 preguntas objetivo ganan una fuente, la Q6 pierde la
suya y el total baja de 11 a 10 de 19. No se corre el LLM y `ENRICHED_INDEX` sigue en `False`. Detalle al final.

Escrito el 2026-12-16, después de descartar `exp/query-rewrite` y `exp/query-rewrite-weighted` (`docs/bitacora.md`).
Actualizado el 2026-12-17, con el cálculo por código (fases 1 y 2a) ya adoptado: referencia calc-phase2a
(✅ 12 · ⚠️ 3 · ❌ 3). El diseño se deja como se aprobó; el resultado está en la última sección.

## Hipótesis

Las fuentes de Q2, Q4, Q8 y Q16 se pierden en el reranker porque la pregunta habla como un dueño de pyme y el
fragmento como la norma. El rewrite demostró que traducir el vocabulario las trae (11 → 15 de 19 fuentes), pero
fusionar varias listas hace perder la fuente de la Q12. El enriquecimiento hace la traducción al revés: una sola vez
por fragmento, al indexar. Así hay una sola lista, no hace falta fusión y no se agrega ninguna llamada al LLM por
pregunta.

**Relación con el cálculo por código:** las fases 1 y 2a fijan en el contexto las fuentes de Q4 (escala y UIT) y de
Q2 y Q16 (tablas de tasas), pase lo que pase en la búsqueda. Eso arregla esas tres preguntas, no la recuperación: es
una ruta fija para lo que el detector reconoce. El enriquecimiento sigue siendo la solución general.

## Diagnóstico del 17/12: las tablas de tasas pierden en el reranker

Puesto de las fuentes de la escala para Q2 y Q16, sin las fases de cálculo (`docs/exp-calc.md`, fase 2):

| Pregunta | Chunk | Denso /297 | Rerank /50 | Rerank /297 |
|---|---|---|---|---|
| Q2 | `dl1269-0007` (escala, art. 5) | 21 | 34 | 72 |
| Q2 | `carpeta-rmt-0006` (tabla de la escala) | 32 | 38 | 86 |
| Q2 | `carpeta-rmt-0005` (tabla mensual) | 38 | 24 | 47 |
| Q16 | `dl1269-0007` | 42 | 37 | 87 |
| Q16 | `carpeta-rmt-0006` | 21 | 38 | 88 |
| Q16 | `carpeta-rmt-0005` | 40 | 41 | 100 |

- **La búsqueda densa sí las trae** entre los 50 candidatos; **el reranker las deja en los puestos 24 a 41**, lejos
  del top-10. El contexto se llena con temas vecinos (suspensión, regímenes, plazos, libros).
- **Ampliar los candidatos las hunde más:** si el reranker ve los 297 chunks, quedan entre el 47 y el 100. No es un
  problema de cuántos candidatos hay, sino de cómo puntúa el reranker una tabla corta de tasas frente a una pregunta
  coloquial.
- **Por eso el enriquecimiento va al texto que ve el reranker**, no solo al embedding: las tablas no traen las
  palabras con que se pregunta por ellas («cuánto pago», «qué porcentaje», «ganancias»).

## Qué se genera

Para cada uno de los 297 fragmentos, `gemma4:26b` (temperatura 0, seed 42, sin thinking) escribe:

- 3 preguntas que el fragmento responde, como las haría el dueño de una micro o pequeña empresa;
- hasta 8 palabras clave coloquiales.

Prompt propuesto (`prompts/enrich_es.txt`), escrito sin mirar las preguntas ni las respuestas del set y sin ejemplos:

```
# INSTRUCCIONES
Te doy un fragmento de una norma o guía tributaria peruana (SUNAT, Régimen MYPE Tributario, Impuesto a la Renta).
Escribe lo que buscaría el dueño de una micro o pequeña empresa, sin formación legal, para encontrar este fragmento:
- PREGUNTAS: 3 preguntas, una por línea, con palabras de uso diario (no términos legales), que este fragmento
  responde o ayuda a responder.
- CLAVES: hasta 8 palabras o frases cortas de uso diario, en una línea, separadas por " | ".
Reglas: no incluyas cifras, fechas ni porcentajes que no estén en el fragmento; no escribas respuestas; no inventes
temas que el fragmento no trata. Responde solo con las líneas PREGUNTAS: y CLAVES:, sin explicaciones.

# FRAGMENTO
{fragmento}
```

## Formato

- `data/processed/enrichment.jsonl` (no versionado, porque deriva de los PDF). Una línea por fragmento:
  `{"chunk_id", "text_sha256", "prompt_sha256", "model", "questions": [3], "keywords": [≤8], "dropped": [...]}`.
  Funciona como caché: solo se regenera un fragmento si cambian su texto, el prompt o el modelo.
- **Texto indexado** (embedding y reranker): la línea de ruta, luego
  `Preguntas: q1 | q2 | q3 · Claves: k1 | … | k8`, y después el cuerpo. El enriquecimiento va arriba para que el
  reranker siempre lo vea, porque trunca a 512 tokens.
- **Texto que ve el LLM al responder:** solo el original de `chunks.jsonl`, nunca el enriquecimiento, porque lo escribió
  un LLM y no es fuente citable. `search` devolverá el texto original por `chunk_id`.
- Colección aparte, `sunat_rmt_enriched`, detrás de un flag `ENRICHED_INDEX = False`. El índice por defecto no se toca.

## Controles

- **Números:** toda cifra del enriquecimiento debe aparecer en el fragmento. Si no aparece, se descarta esa pregunta o
  clave, queda en `dropped` y se cuenta en el reporte.
- **Revisión a mano:** una muestra de 20 fragmentos (5 de tabla, 5 del #7, 5 de normas y 5 al azar) en un xlsx, para que
  Carlos la revise antes de indexar.
- **Fuga del set:** el prompt queda fijo antes de medir y no se ajusta según los resultados del dev-set. El reporte
  incluye la similitud máxima entre las preguntas generadas y las del dev-set, solo como alerta. La confirmación final
  la da el set ciego.
- **Efecto colateral:** con ~60-100 tokens más, los fragmentos que pasan de 512 tokens suben de 82 a ~99-120, así que el
  reranker verá menos cuerpo en esos fragmentos. El reporte lo mide.

## Costo estimado

- **Generación:** son 297 llamadas, con ~360 tokens de fragmento (mediana, 598 como máximo) más ~200 de instrucciones, y
  una salida de ~120-150 tokens. Hoy, una respuesta del eval tarda en mediana 3,9 s, con un prompt de ~4 800 tokens y
  una salida corta. Estimo 3-6 s por fragmento, es decir **15-30 min de GPU, una sola vez**. Es una estimación: primero
  se miden 10 fragmentos y, si la proyección pasa de 45 min, se para y se consulta.
- **Reindexado:** 297 embeddings, menos de 1 min.
- **Por consulta:** 0 llamadas extra al LLM. El rewrite agregaba una llamada por pregunta.

## Métrica principal: el puesto de cada fuente esperada después del reranker

- **Qué se mide:** para las 18 preguntas del dev-set, el puesto de cada fuente esperada después del reranker, con el
  índice por defecto y con `sunat_rmt_enriched`, más si llega al contexto (top-10 y extras). Las 3 `out_of_scope`
  (Q14, Q15, Q18) no tienen fuente esperada: entran a la tabla sin puesto. Quedan 15 preguntas y 19 fuentes con
  puesto.
- **Con las fases de cálculo 1 y 2a apagadas, solo en esta medición.** Fijan las fuentes de Q2, Q4 y Q16 en el
  contexto y ocultarían el efecto del enriquecimiento justo en las preguntas que más lo necesitan. La medición usa
  `diagnose_retrieval`, que llama a la búsqueda directamente y no pasa por `with_calculation`: las fases no
  intervienen y no hace falta un flag nuevo. Se anota en el reporte.
- **Se reporta también:** el puesto denso, el número de fragmentos de más de 512 tokens y la tabla del diagnóstico del
  17/12 (Q2 y Q16) antes y después.

## Plan de medición

1. Prueba con 10 fragmentos: tiempo real y control de números.
2. Generar los 297, con el reporte de descartes y la muestra de 20 para revisión manual. **Pausa para revisión.**
3. Construir `sunat_rmt_enriched`.
4. **Recuperación, sin LLM y sin fases de cálculo:** `diagnose_retrieval` con el índice por defecto y con
   `sunat_rmt_enriched`, con la misma tabla y sin variantes. Puesto de cada fuente esperada después del reranker.
5. **Criterio de recuperación (aprobado el 17/12, fijado antes de medir),** sin las fases de cálculo y frente al
   índice por defecto:
   - **Éxito:** al menos 2 de Q2, Q4, Q8 y Q16 tienen una fuente esperada que entra al contexto.
   - **Veto (a):** ninguna pregunta que hoy es ✅ (en calc-phase2a) pierde todas sus fuentes esperadas del contexto.
   - **Veto (b):** el total de fuentes esperadas en el contexto, de las 19, no baja.
   - **Solo alerta:** perder una fuente cuando la pregunta conserva al menos otra en el contexto, como la Q5 del 16/12
     (4), donde perder la fuente no empeoró el veredicto.
6. **Si pasa en recuperación, la corrida con el LLM, con todo encendido** (fases 1 y 2a incluidas):
   `eval.run --label chunk-enrichment --compare` contra calc-phase2a
   (`eval/results/2026-12-17_0925_calc-phase2a.xlsx`). Carlos califica las filas que cambian y la adopción se decide
   por veredictos: ninguna ✅ empeora y Q14, Q15 y Q18 siguen ✅.
   - En Q2, Q4 y Q16 las fases fijan las fuentes, así que su contexto cambia poco; lo que pueda cambiar ahí viene de
     los otros chunks del top-10.

## Resultado (17/12)

Medido con `scripts.measure_enrichment`, sin LLM y sin fases de cálculo. Dos corridas en procesos distintos dan lo
mismo, y el índice por defecto no cambió. Cada celda es «índice actual → enriquecido»; «no entra» es fuera de los 50
candidatos.

| Q | Hoy | Fuente esperada | Denso | Rerank | En el contexto |
|---|---|---|---|---|---|
| Q1 | ✅ | Cartilla 2025 p. 3 | 1 → 1 | 1 → 1 | sí → sí |
| Q2 | ⚠️ | Carpeta RMT p. 3 | 28 → 31 | 24 → 19 | no → no |
| Q2 | ⚠️ | DL 1269 art. 5 | 21 → 43 | 34 → 35 | no → no |
| Q2 | ⚠️ | DL 1269 art. 6 | 8 → 32 | 13 → 20 | no → no |
| Q3 | ✅ | Carpeta RMT p. 3 / DL 1269 art. 6 | 5 → 6 | 3 → 4 | sí → sí |
| Q4 | ✅ | DL 1269 art. 5 | 1 → 4 | 9 → 5 | sí → sí |
| Q4 | ✅ | Cartilla 2025 p. 3 | 11 → 6 | 16 → 18 | no → no |
| Q5 | ✅ | RS 386-2025 art. 5 | 25 → 15 | 12 → 12 | no → no |
| Q6 | ✅ | RS 386-2025 art. 6 | 15 → 13 | 10 → 12 | sí (extra) → **no** |
| Q7 | ❌ | DL 1269 art. 1 / Carpeta RMT p. 3 | 4 → 3 | 2 → 6 | sí → sí |
| Q8 | ⚠️ | DL 1269 art. 9 | 15 → 5 | 17 → 12 | no → no |
| Q9 | ✅ | Carpeta RMT p. 14 | 1 → 1 | 2 → 1 | sí → sí |
| Q10 | ✅ | DS 403-2016-EF art. 8 | 2 → 1 | 4 → 2 | sí → sí |
| Q11 | ❌ | RS 281-2022 Anexo I | 6 → 3 | 8 → 4 | sí → sí |
| Q12 | ✅ | Carpeta RMT p. 15-16 | 5 → 11 | 9 → 8 | sí → sí |
| Q13 | ❌ | DL 1269 art. 7 | 23 → 2 | 11 → 1 | sí → sí |
| Q16 | ⚠️ | DL 1269 art. 5 | 42 → 43 | 37 → 27 | no → no |
| Q16 | ⚠️ | Carpeta RMT p. 3 | 21 → no entra | 38 → no entra | no → no |
| Q17 | ✅ | Carpeta RMT p. 17-19 | 1 → 1 | 1 → 1 | sí → sí |

| Criterio | Resultado | ¿Cumple? |
|---|---|---|
| Éxito: al menos 2 de Q2, Q4, Q8 y Q16 ganan una fuente | 0 (la Q4 ya tenía una) | no |
| Veto (a): ninguna ✅ pierde todas sus fuentes | la Q6 pierde la única | vetado |
| Veto (b): el total no baja | 11 → 10 de 19 | vetado |

**Por qué no funciona:** el enriquecimiento no distingue los fragmentos entre sí. 195 de los 297 hablan ahora de
«pagar» y 191 de «impuesto», porque casi todo el corpus trata de eso. La tabla mensual sube en la Q2 (puntuación del
reranker 0,03 → 0,11), pero el puesto 10 también sube (0,23 → 0,32). En la Q16, los demás fragmentos se acercan más a la
pregunta y sacan a la Carpeta p. 3 de los 50 candidatos.

**Lo que sí mejora:** Q13 (11 → 1), Q11 (8 → 4) y Q8 (17 → 12, sin llegar al contexto). Son temas concretos, donde las
preguntas generadas sí distinguen el fragmento.

**Diagnóstico:**

- **Más de 512 tokens por el enriquecimiento:** 36 fragmentos. Ocupan 24 → 19 puestos del top-10, sumadas las 18
  preguntas; 21 no aparecen nunca. Solo uno es fuente esperada (`carpeta-rmt-0020`, Q17) y sigue en el contexto: el
  truncado no explica el resultado.
- **Preguntas repetidas en 3 o más fragmentos:** las tienen 48 fragmentos. Ocupan 35 → 35 de los 180 puestos del top-10:
  no desplazan a los demás.
- **Los marcados en la revisión:** `dl1269-0005` ❌ entra una vez, como extra (Q7); `rs386-0007` ❌ sigue en la Q16,
  donde ya estaba; `rs386-0015` ⚠️ no entra nunca.
- **Muestra revisada a mano (Carlos):** ✅ 14 · ⚠️ 4 · ❌ 2. El prompt no se ajustó.
