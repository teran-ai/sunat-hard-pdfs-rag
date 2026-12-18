<a href="https://rag-sunat-pdf.vercel.app">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/img/banner-es-dark.svg">
    <img src="docs/img/banner-es-light.svg" alt="Cuando el PDF es difícil, ¿dónde se pierde la respuesta? Una fila del cronograma oficial con los últimos dígitos del RUC y, debajo, la misma fila leída por el OCR, sin ellos." width="100%">
  </picture>
</a>

# sunat-hard-pdfs-rag

[English version](README.md)

**Un RAG local sobre PDF tributarios difíciles de leer: escaneados, páginas a varias columnas y tablas.** Responde preguntas
sobre el Régimen MYPE Tributario (RMT), cita el documento y la página de cada afirmación, y dice qué no cubren sus fuentes.
Cada respuesta se calificó a mano, y cada fallo se rastreó hasta la capa que lo causó. 100 % local con Ollama, sin APIs
externas.

**[Sitio en vivo](https://rag-sunat-pdf.vercel.app)** · [Resultados](#resultados) ·
[Lo difícil](#lo-difícil-leer-el-pdf) · [Cómo funciona](#cómo-funciona) · [Experimentos](#experimentos) ·
[Instalación](#instalación) · [Uso](#uso) · [Límites](#limitaciones-conocidas) · [Documentación](#documentación)

## Resultados

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/results-es-dark.svg">
  <img src="docs/img/results-es-light.svg" alt="Aciertos por set: ciego, 9 de 15; demo, 17 de 22; desarrollo, 12 de 18. La tabla de abajo tiene todas las cifras." width="100%">
</picture>

Calificados a mano con el mismo criterio en los tres sets. Una cita ausente o equivocada no cambia el veredicto; se cuenta
aparte.

| Set | Preguntas | ✅ Correctas | ⚠️ Parciales | ❌ Incorrectas |
|---|---:|---:|---:|---:|
| **Ciego**, una sola corrida con el sistema congelado (2026-12-17) | 15 | 9 | 4 | 2 |
| **Demo**, una sola corrida con el sistema congelado (2026-12-18); no es ciego | 22 | 17 | 1 | 4 |
| **Desarrollo**, usado para ajustar el sistema | 18 | 12 | 3 | 3 |

**Los sets nunca se suman**, porque cada uno mide algo distinto. El de demo lo escribió quien ya conocía el corpus y los
fallos del sistema. El ciego se leyó para verificarlo y para diseñar el paso de cálculo, así que no es del todo ciego, y sus
preguntas no se publican.

<details>
<summary><b>Set ciego por tipo</b></summary>

| Tipo | n | ✅ | ⚠️ | ❌ | Error de cita |
|---|---:|---:|---:|---:|---:|
| calc | 1 | 0 | 1 | 0 | 0 |
| false_premise | 1 | 1 | 0 | 0 | 0 |
| guide | 4 | 2 | 2 | 0 | 1 |
| norm | 4 | 3 | 0 | 1 | 0 |
| out_of_scope | 2 | 2 | 0 | 0 | 0 |
| partial | 2 | 0 | 1 | 1 | 0 |
| table | 1 | 1 | 0 | 0 | 0 |
| **total** | **15** | **9** | **4** | **2** | **1** |

- **Fallo más grave (B3, `norm`):** la respuesta presenta como vigente un artículo derogado, aunque el fragmento que
  recibió trae la derogación.
- n es pequeño: los tipos con 1 o 2 filas no permiten conclusiones. Es una sola corrida de un sistema sensible a cambios
  mínimos del prompt. Detalle: [`docs/plan-blind-run.md`](docs/plan-blind-run.md).

</details>

### Dónde se pierden las respuestas

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/layers-es-dark.svg">
  <img src="docs/img/layers-es-light.svg" alt="Parciales y fallos por capa. Set de desarrollo: extracción 1, fragmentación 0, recuperación 3, generación 2. Set de demo: extracción 1, fragmentación 0, recuperación 1, generación 3." width="100%">
</picture>

Una respuesta mala no dice qué arreglar. Cada una se rastreó a mano hasta la capa que la perdió: el PDF se leyó mal, el dato
quedó partido entre fragmentos, el fragmento no llegó al modelo, o el modelo lo tenía y aun así respondió mal.

## Lo difícil: leer el PDF

Si al leer el PDF se pierde un dato, ningún modelo lo recupera. Estos problemas aparecieron en el corpus y se arreglaron uno
por uno:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/reading-es-dark.svg">
  <img src="docs/img/reading-es-light.svg" alt="Antes y después. OCR, números conservados: de 74,0 % a 97,6 %. Columnas, texto en su orden: de 46,5 % a 90,3 %." width="100%">
</picture>

| Problema | Qué pasaba | Arreglo | Antes → después |
|---|---|---|---|
| **El OCR cambia números de artículo** | Lee el `°` como `9`: el artículo 85° sale 859 | Reponer el `°`, solo en texto que pasó por OCR | Números conservados: 74,0 % → 97,6 % |
| **Páginas a varias columnas** | Leer de lado a lado intercala dos normas | Recortar y leer cada columna entera, por documento | Continuidad: 46,5 % → 90,3 % |
| **Tablas sin contexto** | Dos cronogramas son idénticos salvo las fechas | Cada tabla es un fragmento y lleva el párrafo que la introduce | Q5 de desarrollo: ❌ → ✅ |
| **Llamadas a notas en celdas** | El número de la nota se pega a la palabra o a la cifra | Separar los dígitos pequeños y elevados también en las tablas | Llamadas pegadas: 7 → 0 |
| **Definiciones en dos columnas** | La segunda línea de un término se lee dentro de la definición vecina | Esa línea vuelve a su término | Fragmentos mezclados: 2 → 0 |

**Un error por carácter bajo esconde números corruptos.** El decreto escaneado tenía solo 0,4 % de caracteres equivocados,
pero había perdido la cuarta parte de sus números. En un texto legal, la cifra que importa es cuántos números sobreviven. En
un escaneado que no se usó para escribir la regla del `°`, pasó de 93,5 % a 97,1 %, con una corrección falsa.

**Sin resolver:** en el cronograma mensual escaneado, el OCR lee las siete fechas de cada fila, pero pierde la cabecera que
dice a qué dígito del RUC corresponde cada una. Ninguna opción de OCR probada la recuperó sin empeorar el otro escaneado. El
sitio lo muestra como un caso abierto.

Los dos escaneados son **sintéticos**: se rasterizaron los PDF oficiales con ruido y una rotación leve. Así se conserva el
texto exacto como referencia y el OCR se puede medir.

[![Problemas resueltos al leer los PDF, con un dibujo y las cifras de antes y después](docs/img/web-fixes.webp)](https://rag-sunat-pdf.vercel.app/pdf-dificiles/)

## Cómo funciona

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/pipeline-es-dark.svg">
  <img src="docs/img/pipeline-es-light.svg" alt="Una vez por documento: extraer, limpiar, fragmentar, indexar. En cada pregunta: buscar, reordenar, calcular, responder." width="100%">
</picture>

- **Corpus:** 7 documentos oficiales, 297 fragmentos de máximo 600 tokens. Lista, enlaces y por qué está cada uno:
  [`docs/corpus.md`](docs/corpus.md).
- **Extracción:** pdfplumber, y Tesseract solo para los escaneados y las páginas sin texto. Los datos personales de los
  ejemplos de las guías se enmascaran antes de indexar.
- **Recuperación:** el coseno exacto sobre embeddings de bge-m3 da 50 candidatos; el reranker deja 10, con máximo 4 por
  documento, más hasta 2 que el tope dejó fuera.
- **Cálculo por código:** si la pregunta da una renta neta, el código calcula el impuesto anual y el modelo solo lo explica.
  Si pide las tasas sin un monto, sus fuentes se agregan al contexto.
- **Respuesta:** `gemma4:26b` con temperatura 0 y semilla fija, usando solo esos fragmentos. Después, el código reescribe
  cualquier cita alterada en su forma exacta y agrega el aviso.

Los modelos y sus revisiones están fijados en [`src/config.py`](src/config.py), y cada corrida registra la versión de Ollama:
una actualización automática cambió 8 de 18 respuestas con el mismo modelo y el mismo contexto.

## Experimentos

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/progress-es-dark.svg">
  <img src="docs/img/progress-es-light.svg" alt="Set de desarrollo: de 8 aciertos, 4 parciales y 6 fallos en la línea base a 12, 3 y 3 tras el último cambio adoptado." width="100%">
</picture>

Se midieron 21 cambios, uno a la vez: **9 adoptados y 12 descartados**. El gráfico muestra los adoptados que movieron el
puntaje. Uno de ellos lo bajó y se quedó, porque corregía un número de ley equivocado.

| | Cambio | Por qué |
|---|---|---|
| ✅ | Top 10 en lugar de top 8 | Las fuentes que quedaban en los puestos 9 y 10 llegan al modelo |
| ✅ | Contexto de las tablas | Sin su párrafo, no se sabe a quién aplica un cronograma |
| ✅ | Búsqueda exacta en lugar de HNSW | Misma calidad; el índice aproximado daba otros candidatos en cada proceso |
| ✅ | Impuesto calculado en código | El modelo tenía las dos tasas y omitía una |
| ❌ | Reescritura de la pregunta (3 variantes) | Encuentra más fuentes, pero rompe respuestas que eran correctas |
| ❌ | Enriquecer los fragmentos con un LLM | Casi todo el corpus habla de pagar impuestos: también suben los que compiten |
| ❌ | Más reglas en el prompt (3 variantes) | Cambiaron de 10 a 12 de 18 respuestas sin una mejora que lo justifique |
| ❌ | Imagen al doble, binarización, otros modos de OCR | Empeoran al menos uno de los dos escaneados |

Todos, con sus cifras: [sitio](https://rag-sunat-pdf.vercel.app/experimentos/) ·
[`eval/experiments.csv`](eval/experiments.csv) · [`docs/bitacora.md`](docs/bitacora.md).

## Instalación

Python 3.14, [Tesseract](https://github.com/tesseract-ocr/tesseract) con español (`spa`) y [Ollama](https://ollama.com) con
`gemma4:26b`. Los comandos usan Git Bash en Windows; en Linux o macOS, cambia `.venv/Scripts/python` por
`.venv/bin/python`.

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
ollama pull gemma4:26b
```

<details>
<summary><b>torch: GPU o CPU</b></summary>

`requirements.txt` instala torch desde PyPI, que en Windows es la versión solo para CPU. Funciona, pero más lento. Para una
GPU NVIDIA hay que instalar la versión CUDA. No basta con fijar `torch==2.15.0`, porque pip considera que la versión `+cpu`
instalada ya lo cumple:

```bash
.venv/Scripts/python -m pip install "torch==2.15.0+cu134" --index-url https://download.pytorch.org/whl/cu134
.venv/Scripts/python -c "import torch; print(torch.__version__, torch.cuda.is_available())"   # 2.15.0+cu134 True
```

</details>

## Uso

**1. Construir el índice.** Los PDF no se versionan: el primer script los descarga de los sitios oficiales y comprueba su
sha256.

```bash
export TESSERACT_CMD="C:/Program Files/Tesseract-OCR/tesseract.exe"
.venv/Scripts/python -m scripts.download             # PDF oficiales -> data/raw/
.venv/Scripts/python -m scripts.make_scans           # escaneados sintéticos -> data/scanned/ (semilla fija)
.venv/Scripts/python -m scripts.download_tokenizer   # tokenizador de bge-m3, una vez
.venv/Scripts/python -m scripts.chunk                # -> data/processed/chunks.jsonl
.venv/Scripts/python -m scripts.report_chunks        # resumen y chequeos (exit 1 si uno falla)
.venv/Scripts/python -m src.index                    # embeddings -> Chroma, data/index/
```

**2. Correr la evaluación.** Escribe un Excel en `eval/results/` con las respuestas, los chequeos automáticos y una columna
vacía para la calificación manual.

```bash
.venv/Scripts/python -m eval.run --label mi-corrida                           # las 18 preguntas de desarrollo
.venv/Scripts/python -m eval.run --label mi-corrida --ids 1,4                 # solo algunas
.venv/Scripts/python -m eval.run --label mi-corrida --compare <calificada.xlsx>   # calificar solo lo que cambió
```

**3. Tests.** `.venv/Scripts/python -m pytest -q tests`

Con los modelos ya en la caché local, `HF_HUB_OFFLINE=1` evita que se consulten en línea.

## El sitio

[![Página de evaluación: resultados del set ciego con su advertencia, su barra de puntaje y el detalle por tipo](docs/img/web-evaluation.webp)](https://rag-sunat-pdf.vercel.app/evaluacion/)

[rag-sunat-pdf.vercel.app](https://rag-sunat-pdf.vercel.app) es un sitio estático en Next.js con las 40 preguntas de los sets
de demo y de desarrollo: sus respuestas, citas, fragmentos recuperados, calificación y, si fallan, la capa. **Las respuestas
están pregeneradas por este sistema corriendo en local**, así que no se pueden hacer preguntas propias. Páginas, datos y
despliegue: [`web/README.es.md`](web/README.es.md).

## Estructura del proyecto

```
src/        extracción, fragmentación, índice, búsqueda, cálculo y respuesta
scripts/    descargas, reportes, diagnóstico, exportación al sitio, imágenes de este README
prompts/    prompts, en español
eval/       sets de preguntas, corridas calificadas, experimentos
tests/      suite de pytest
docs/       corpus, bitácora, playbook, diseño de cada experimento
web/        sitio estático (Next.js)
data/       PDF, escaneados, fragmentos e índice; nunca se versiona
```

## Limitaciones conocidas

- **Premisas falsas (generación):** el modelo no corrige la premisa aunque la fuente está en su contexto. En la Q7
  (desarrollo) y la Q19 (demo) dice que los documentos no cubren la pregunta; en la Q20 (demo) responde como si la premisa
  fuera cierta. De las 4 preguntas de este tipo en los tres sets, solo acertó la del set ciego.
- **Artículo derogado (generación):** en la B3 (set ciego) presenta como vigente un artículo derogado, aunque el fragmento
  que recibió trae la derogación.
- **Cronograma escaneado (extracción):** se pierde la cabecera con los dígitos del RUC, así que no se sabe de quién es cada
  fecha.
- **Una lista sin su introducción (fragmentación):** `cartilla-2025-0016` termina en la frase que introduce una lista, y el
  fragmento siguiente empieza la lista sin ella.
- **Corpus y sets pequeños:** un solo tema, 7 documentos y tres sets de 15 a 22 preguntas.
- **No es asesoría tributaria:** las respuestas son referenciales, con documentos vigentes al 14/12/2026. Este no es un
  proyecto de la SUNAT.

## Documentación

| Documento | Qué tiene |
|---|---|
| [`docs/playbook.es.md`](docs/playbook.es.md) | Cómo se construyó este RAG, fase por fase, con prompts reutilizables |
| [`docs/bitacora.md`](docs/bitacora.md) | Decisiones, cifras y errores, día por día |
| [`docs/corpus.md`](docs/corpus.md) | Documentos, enlaces oficiales y vigencia |
| [`docs/extraction-report.md`](docs/extraction-report.md) | Extracción y OCR, página por página |
| `docs/exp-*.md` | Diseño y resultado de los experimentos más grandes |
| [`eval/README.md`](eval/README.md) | Sets de preguntas y calificación |

Las imágenes de este README se dibujan desde las cifras publicadas con `python -m scripts.readme_images`. Los documentos
oficiales pertenecen a sus emisores.
