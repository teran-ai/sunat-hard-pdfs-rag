"""Project configuration: paths and parameters shared by the scripts."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"          # official PDFs, as downloaded (sha256-checked)
SCANNED_DIR = DATA_DIR / "scanned"  # synthetic scans made from RAW_DIR
DOCS_DIR = ROOT / "docs"

# Synthetic scans (docs/corpus.md, decision 1)
SCAN_SEED = 20261214
SCAN_DPI = 200
SCAN_NOISE_SIGMA = 8.0      # gaussian noise, in grey levels (0-255)
SCAN_BLUR_RADIUS = 0.5
SCAN_MAX_ROTATION = 0.8     # degrees, drawn per page in [-max, +max]
SCAN_JPEG_QUALITY = 75

# Tesseract binary: not on PATH on purpose. Set TESSERACT_CMD to tesseract.exe.
TESSERACT_CMD = os.environ.get("TESSERACT_CMD", r"C:\Program Files\Tesseract-OCR\tesseract.exe")
OCR_LANG = "spa"
OCR_DPI = SCAN_DPI          # render pages for OCR at the scans' own resolution (no resampling)
# exp-ocr (docs/exp-ocr.md, docs/bitacora.md 2026-12-14). Number recall #2 / #5, default = 74.0 % / 92.3 %.
OCR_SCALE = 1.0             # option a (2.0) DISCARDED: 73.2 % / 81.7 %, twice the time
OCR_PSM: int | None = None  # option b DISCARDED: psm 4 = 74.0 % / 91.3 %, psm 6 = 74.0 % / 90.4 %; None = default 3
# option c ADOPTED: src/ocr_fix.py on OCR output only (never on text layers): #2 74.0 % -> 94.3 %, #5 unchanged.
# Tuned on #2 itself (overfitting risk); known false positive: "artículo 119." written without °, as in #1.
# 2026-12-15: + plural "artículos 78° y 849" and "N9 1269" (0 changes on every digital original): #2 94.3 % -> 97.6 %,
# validation #1 96.4 % -> 97.1 %.
OCR_FIX_DEGREE = True
# exp-ocr-round2 (docs/exp-ocr-round2.md), both DISCARDED: number recall #5 / #2, default = 92.3 % / 94.3 %.
# otsu = 89.4 % / 92.7 % (0 of 8 #5 headers); degray = 94.2 % / 93.5 % (2 of 8 headers, but #2 drops).
OCR_PREPROCESS: str | None = None   # None | "otsu" (binarize) | "degray" (shaded background -> white)
OCR_GRAY_THRESHOLD = 150            # degray: lighter pixels become white. #5 shaded cells measure ~190, text < 128
OCR_MIN_CHARS = 50          # a page with fewer extracted characters is OCR'd
OCR_MIN_IMAGE_AREA = 0.5    # a page whose images cover more than this share of its area is OCR'd

# Chunking (docs/bitacora.md, plan of 2026-12-14). Tokens are counted with the tokenizer of the embedding model.
EMBEDDING_MODEL = "BAAI/bge-m3"
TOKENIZER_REVISION = "5617a9f61b028005a4858fdac845db406aefb181"   # commit of the model repo, pinned
TOKENIZER_SHA256 = "21106b6d7dab2952c1d496fb21d5dc9db75c28ed361a05f5020bbba27810dd08"
TOKENIZER_URL = f"https://huggingface.co/{EMBEDDING_MODEL}/resolve/{TOKENIZER_REVISION}/tokenizer.json"
TOKENIZER_PATH = DATA_DIR / "models" / "bge-m3" / "tokenizer.json"
CHUNK_MAX_TOKENS = 600      # starting point of the previous project; adjusted with data
CHUNK_TINY_TOKENS = 30      # a chunk under this joins the next one of its section (the previous if last)
CHUNK_OVERLAP_TOKENS = 80
CHUNK_MIN_TOKENS = 100      # guide sections below this are merged with the next one (articles never are)
TABLE_CONTEXT_MAX_TOKENS = 80
CHUNKS_PATH = DATA_DIR / "processed" / "chunks.jsonl"

# Retrieval and answers: the final configuration of peru-university-regulations-rag (its config.py and
# docs/base-proyectos-rag.md, section 6), reused as is for the baseline. Models are loaded from the local Hugging Face
# cache at a pinned revision; set HF_HUB_OFFLINE=1 so nothing is downloaded.
EMBEDDING_REVISION = TOKENIZER_REVISION
EMBEDDING_BATCH_SIZE = 16
RERANKER_MODEL = "BAAI/bge-reranker-v2-m3"   # Apache-2.0, no trust_remote_code
RERANKER_REVISION = "953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e"
RERANKER_MAX_LENGTH = 512   # longer (question, chunk) pairs are truncated: see docs/bitacora.md (baseline)
RERANK_CANDIDATES = 50
TOP_K = 10                  # 8 in the baseline; 10 adopted after run A (docs/bitacora.md, 2026-12-15)
MAX_PER_DOC = 4             # at most this many chunks of one document in the top-k; None or 0 = off
EXTRA_CAP: int | None = 6   # then up to MAX_EXTRA_CHUNKS more that a cap of EXTRA_CAP per document lets in
MAX_EXTRA_CHUNKS = 2
# Multi-query, OFF in the final configuration (failed in both previous projects); kept as an experiment.
QUERY_REWRITE = False
REWRITE_VARIANTS = 3
RRF_K = 60
# Weight of the original question in the RRF fusion of multi-query (each variant weighs 1). 1 = plain RRF, measured
# on 2026-12-16 (exp/query-rewrite, discarded); 2 is exp/query-rewrite-weighted, passed explicitly while measured.
REWRITE_ORIGINAL_WEIGHT = 1
# Ranking of the candidates: "rerank" (the reranker's order, default) or "rrf" (RRF of the dense and the reranker
# ranks, k=RRF_K). rrf DISCARDED after run B (docs/bitacora.md, 2026-12-15): kept only to reproduce it.
RANKING = "rerank"
RANKINGS = ("rerank", "rrf")
# Dense candidates: "exact" (cosine over every stored embedding, 297 chunks: one matrix product, the same list in every
# process) or "hnsw" (Chroma's approximate index). HNSW gave another top-50 across processes in Q10, Q13, Q14 and Q15;
# "exact" is the default since docs/bitacora.md, 2026-12-16 (12). "hnsw" is kept to reproduce the earlier runs.
DENSE_SEARCH = "exact"
DENSE_SEARCHES = ("hnsw", "exact")

INDEX_DIR = DATA_DIR / "index"
COLLECTION = "sunat_rmt"
# Chunk enrichment (docs/exp-enrichment.md), an experiment: a second collection whose embeddings and reranker text carry
# the generated questions and keywords (src/enrich.py). Off by default; the default collection is not touched by it.
COLLECTION_ENRICHED = "sunat_rmt_enriched"
ENRICHED_INDEX = False

OLLAMA_URL = "http://localhost:11434"
LLM_MODEL = "gemma4:26b"
LLM_TEMPERATURE = 0
LLM_SEED = 42
LLM_NUM_CTX = 12288         # 8192 in the baseline, raised with TOP_K = 10 (run A); reaching it is an error
LLM_THINK = False
LLM_TIMEOUT_S = 300
PROMPTS_DIR = ROOT / "prompts"
PROMPT_TEMPLATE = PROMPTS_DIR / "answer_es.txt"
REWRITE_PROMPT = PROMPTS_DIR / "rewrite_es.txt"


def embedding_device() -> str:
    """'cuda' when a CUDA build of torch sees a GPU, otherwise 'cpu'. A function so that importing config does not
    import torch."""
    import torch
    return "cuda" if torch.cuda.is_available() else "cpu"


def utf8_console() -> None:
    """Write stdout and stderr in UTF-8: the Windows console defaults to cp1252, which cannot print «✅» or «⚠️»
    (without this, a run needed PYTHONIOENCODING=utf-8)."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure") and (stream.encoding or "").lower().replace("-", "") != "utf8":
            stream.reconfigure(encoding="utf-8")
