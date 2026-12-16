# sunat-hard-pdfs-rag

[Versión en español](README.es.md)

Local RAG over hard-to-parse SUNAT PDFs (tables, scanned docs, multi-column layouts) — evaluated with a hand-graded question set. 100% local with Ollama.

## Installation

Python 3.14, Tesseract with Spanish, and Ollama with `gemma4:26b`.

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
```

**torch: GPU or CPU.** `requirements.txt` pulls torch from PyPI, which on Windows is the CPU-only build. It works, only
slower. For an NVIDIA GPU, install the CUDA build; pinning `torch==2.15.0` alone is not enough, because pip treats the
installed `+cpu` build as satisfying it:

```bash
.venv/Scripts/python -m pip install "torch==2.15.0+cu134" --index-url https://download.pytorch.org/whl/cu134
.venv/Scripts/python -c "import torch; print(torch.__version__, torch.cuda.is_available())"   # 2.15.0+cu134 True
```

The embedding model and the reranker are read at the revisions pinned in `src/config.py`.
