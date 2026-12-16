# Diseño: exp/chunk-enrichment (sin implementar)

Escrito el 2026-12-16, después de descartar `exp/query-rewrite` y `exp/query-rewrite-weighted` (`docs/bitacora.md`).
Nada de esto está en el código; se implementa solo con aprobación.

## Hipótesis

Las fuentes de Q2, Q4, Q8 y Q16 se pierden en el reranker porque la pregunta habla como un dueño de pyme y el
fragmento como la norma. El rewrite demostró que traducir el vocabulario las trae (11 → 15 de 19 fuentes), pero
fusionar varias listas hace perder la fuente de la Q12. El enriquecimiento hace la traducción al revés: una sola vez
por fragmento, al indexar. Así hay una sola lista, no hace falta fusión y no se agrega ninguna llamada al LLM por
pregunta.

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

## Plan de medición

1. Prueba con 10 fragmentos: tiempo real y control de números.
2. Generar los 297, con el reporte de descartes y la muestra de 20 para revisión manual. **Pausa para revisión.**
3. Construir `sunat_rmt_enriched`.
4. `diagnose_retrieval` antes y después, con la misma tabla y sin variantes, más el conteo de fragmentos de más de 512
   tokens.
5. Mismo criterio de adopción: al menos 2 de Q2, Q4, Q8 y Q16 mejoran en recuperación, ninguna ✅ pierde su fuente del
   contexto, y Q14, Q15 y Q18 siguen ✅.
6. Si pasa en recuperación: `eval.run --label chunk-enrichment --compare eval/results/2026-12-15_above-far.xlsx`.
   Carlos califica las filas que cambian y la adopción se decide por veredictos.
