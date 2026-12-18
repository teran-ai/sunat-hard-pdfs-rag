# Evaluación

`dev-set.xlsx` contiene el set de desarrollo: 18 preguntas, congeladas el 2026-12-15 (`verified` = `CONGELADO`). No se
modifica mientras corren los experimentos.

| Columna | Contenido |
|---|---|
| `id`, `question`, `type` | Número de fila, pregunta en español, tipo de pregunta |
| `expected_answer` | Respuesta esperada, en pocas líneas |
| `expected_sources` | `;` entre fuentes, ` / ` entre alternativas que cuentan como una sola: `DL 1269 art. 5`, `Carpeta RMT p. 3`, `Carpeta RMT p. 15-16`, `RS 281-2022 Anexo I` (el documento entero). `eval.compare.find` las resuelve a chunks |
| `evidence` | Cita de máximo 2 líneas, con documento y página, que respalda la respuesta esperada (el único lugar con extractos) |
| `must_say`, `must_not_say` | Términos separados por ` \| `; las alternativas dentro de un término, por ` / ` |
| `evidence_check` | Solo en `demo-set.xlsx`: la llena `scripts.check_evidence` (`OK`, `OTRA_PAGINA:<n>`, `NO_ENCONTRADA`). Dice si la cita está en la página citada; no es un veredicto |

## Reglas del comparador (`eval/compare.py`)

- Se ignoran mayúsculas, tildes y espacios.
- Un término debe empezar al inicio de una palabra y puede terminar dentro de ella (`cerrad` encuentra «cerrada»).
- Los numerales legales entre paréntesis («dos (2) años») se leen con y sin la cifra.
- Los chequeos ayudan a la calificación manual; nunca son el veredicto.

## Cómo se corre

```bash
HF_HUB_OFFLINE=1 .venv/Scripts/python -m eval.run --label baseline
```

Escribe `eval/runs/<fecha>_<HHMM>_<etiqueta>.jsonl` (no versionado) y `eval/results/<fecha>_<HHMM>_<etiqueta>.xlsx`
(versionado; las corridas anteriores al 2026-12-16 no llevan `HHMM`). El veredicto (✅/⚠️/❌) y la nota se escriben a
mano en la hoja `results`. La hoja `summary` guarda la configuración (modelos, recuperación, LLM, versión de Ollama y digest del modelo, chunking, commit) y
los chequeos por tipo; la consola imprime los mismos chequeos al final de la corrida.

`--base <calificada.xlsx>` (alias `--compare`) marca las respuestas que cambiaron frente a una corrida calificada y copia
su veredicto en las filas sin cambio, así que solo se califican las filas que cambiaron. Para verlas:

```bash
.venv/Scripts/python -m eval.show_changed --label <etiqueta> [--always 12,13]
```

`--questions <archivo.xlsx>` corre otro set con las mismas columnas (solo las filas `CONGELADO`). El Excel de
`eval/demo-set.xlsx` va a `eval/demo-results/`, que se versiona; el de cualquier otro, a `eval/blind-results/`, que git
ignora, porque contiene las preguntas y las respuestas. Añade la columna manual «Error de
cita» (sí/no), que no cambia el veredicto, y en `summary` la tabla por tipo con los conteos que se publican.
