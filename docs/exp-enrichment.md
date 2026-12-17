# Diseño: exp/chunk-enrichment (sin implementar)

Escrito el 2026-12-16, después de descartar `exp/query-rewrite` y `exp/query-rewrite-weighted` (`docs/bitacora.md`).
Actualizado el 2026-12-17, con el cálculo por código (fases 1 y 2a) ya adoptado: referencia calc-phase2a
(✅ 12 · ⚠️ 3 · ❌ 3). Nada de esto está en el código; se implementa solo con aprobación.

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
