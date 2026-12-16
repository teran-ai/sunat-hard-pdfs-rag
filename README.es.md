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
