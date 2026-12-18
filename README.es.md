# sunat-hard-pdfs-rag

[English version](README.md)

RAG local sobre PDF de SUNAT difíciles de leer (tablas, documentos escaneados, páginas a varias columnas), evaluado con
un set de preguntas calificado a mano. Funciona 100 % en local con Ollama.

## Instalación

Python 3.14, Tesseract con español y Ollama con `gemma4:26b`.

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
```

**torch: GPU o CPU.** `requirements.txt` instala torch desde PyPI, que en Windows es la versión solo para CPU. Funciona,
pero más lento. Para una GPU NVIDIA hay que instalar la versión CUDA. No basta con fijar `torch==2.15.0`, porque pip
considera que la versión `+cpu` instalada ya lo cumple:

```bash
.venv/Scripts/python -m pip install "torch==2.15.0+cu134" --index-url https://download.pytorch.org/whl/cu134
.venv/Scripts/python -c "import torch; print(torch.__version__, torch.cuda.is_available())"   # 2.15.0+cu134 True
```

El modelo de embeddings y el reranker se cargan en las revisiones fijadas en `src/config.py`.

## Resultados

Calificados a mano con el mismo criterio en los dos sets: ✅ correcta, ⚠️ parcial, ❌ incorrecta. Una cita ausente o
equivocada no cambia el veredicto; se cuenta aparte.

| Set | n | ✅ | ⚠️ | ❌ |
|---|---|---|---|---|
| Set ciego, una sola corrida con el sistema congelado (2026-12-17) | 15 | 9 | 4 | 2 |
| Dev-set, usado para ajustar el sistema | 18 | 12 | 3 | 3 |

Set ciego por tipo:

| Tipo | n | ✅ | ⚠️ | ❌ | Error de cita |
|---|---|---|---|---|---|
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
- **Límites:** el set ciego se leyó para verificarlo y para diseñar el paso de cálculo, así que no es del todo ciego. n es
  pequeño: los tipos con 1 o 2 filas no permiten conclusiones. Es una sola corrida de un sistema sensible a cambios
  mínimos del prompt. Las preguntas no se publican.
- Detalle: `docs/plan-blind-run.md`.

## Limitaciones conocidas

- **Q7 (dev-set), generación:** responde que los documentos no cubren la pregunta, en vez de corregir su premisa falsa, aunque la fuente está en el contexto.
- **`cartilla-2025-0016`, fragmentación:** el fragmento termina en la frase que introduce una lista, y el siguiente empieza la lista sin ella.
- **B3 (set ciego), generación:** presenta como vigente un artículo derogado, aunque el fragmento que recibió trae la derogación.
