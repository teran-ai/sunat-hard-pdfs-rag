# Plan del set de demo (corrido y calificado)

Escrito y aprobado por Carlos el 2026-12-18. 22 preguntas para publicar en la web junto al dev-set. No ajusta nada: si una falla, se muestra con su diagnóstico.

## Qué se congela
- **Código:** `src/` y `prompts/` como en `5d1f8c9` (corrida ciega), sin cambios desde entonces. Solo cambia `eval/run.py`, dónde escribe.
- **Chunks:** sha256 `335ad722ab04` (definition-terms). **Prompt:** `answer_es.txt`, sha256 `60d402780f4f`.
- **Búsqueda:** bge-m3 `5617a9f61b`, coseno exacto, 50 candidatos; bge-reranker-v2-m3 `953dc6f6f8`, top-10, máx. 4 por documento, 2 extra.
- **LLM:** gemma4:26b, digest `001e5dafc3c7`, temperatura 0, seed 42, `num_ctx` 12288; Ollama 0.40.23.
- **Cálculo por código** activo (fases 1 y 2a); rewrite y enriquecimiento apagados.
- **Set:** `eval/demo-set.xlsx`, 22 filas `CONGELADO` por Carlos, sha256 `a878399288ae`. Comprobaciones previas en verde el 2026-12-18.

## Reparto
- **Por tipo (22):** guide 5, norm 4, table 3, calc 2, cross_doc 2, partial 2, false_premise 2, out_of_scope 2.
- **Por documento principal (20; las 2 out_of_scope no tienen):** #1 4, #2 3, #4 2, #5 1, #6 3, #7 5, #8 2.
- **Difíciles:** 6 (mínimo 4): escaneados #2 y #5, columnas #4.
- **El #3 no está en el índice** (`docs/corpus.md`): es el mismo D. Leg. 1269 del #1. Las columnas se prueban solo con el #4.

## Reglas de las preguntas
- Lenguaje de dueño de pyme, sujeto claro y una sola lectura posible (lección de la Q6).
- Las propone Claude desde los PDF y las verifica Carlos. `expected_answer` sale solo de la página citada.
- Se escriben sin consultar al sistema ni elegir según lo que acierta. Sin datos personales en la evidencia.
- **Sin repetir ni parafrasear:** `scripts/check_overlap.py` compara con el dev-set y el set ciego, y las 22 entre sí. Alerta: coseno de bge-m3 ≥ 0,80 o ≥ 60 % de palabras de contenido comunes. Imprime solo ids y similitud; lo marcado se reescribe.
- Carlos revisa cada fila contra el PDF y escribe `CONGELADO` en `verified`; `eval.run` solo lee esas filas.

## Corrida y calificación
- **Antes:** suite completa y `report_chunks` en verde, los sha256 de arriba, las 22 filas congeladas y los 18 prompts del dev-set iguales a definition-terms. Se corre solo con el visto bueno de Carlos.
- **Una sola corrida** (`--label demo`). Se repite solo por fallo técnico, con el motivo anotado.
- **Califica Carlos** con el criterio del set ciego: ✅ / ⚠️ / ❌ y «Error de cita» aparte. Cada ⚠️ o ❌ lleva su capa: extracción, fragmentación, recuperación o generación.
- **Se publica todo:** `eval/demo-set.xlsx` y `eval/demo-results/`, versionados, sea cual sea el resultado.
- **Límite:** no es ciego; quien lo escribe conoce el corpus, el dev-set y los fallos del sistema. Se reporta aparte, sin sumarlo a los otros.

## Decisiones de Carlos (2026-12-18)
1. Las columnas se prueban solo con el #4.
2. La excepción de `CLAUDE.md` se amplía a `eval/demo-results/`: respuestas completas del set de demo. Del set ciego no se publica nada.
3. Umbrales de similitud aprobados; `scripts/check_overlap.py` se versiona.
4. Rama `eval/demo-set`, creada desde `main` después de fusionar `docs/close-project`.
