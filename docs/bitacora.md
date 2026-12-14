# Bitácora por día

Qué se hizo, qué se decidió y qué quedó pendiente cada día de trabajo.

## Lunes 14/12 · Corpus e ingesta (fase 1)

- **Corpus:** tema RMT, 7 documentos indexables congelados "vigentes al 14/12/2026" (`docs/corpus.md`, PR #1).
- **Ingesta, rama `feat/ingestion`:** entorno Python 3.14 con dependencias fijadas y estructura `src/ scripts/ tests/`.
- **Descarga:** 8 PDF oficiales con SHA-256 fijado en `src/corpus.py`; 8/8 coinciden.
- **Escaneados #2 y #5:** 200 dpi, ruido, rotación ±0,8°, semilla 20261214; dos corridas dan píxeles idénticos.
- **OCR (Tesseract 5.4, spa):** #2 CER 0,4 % pero recall de números 74 %: lee `°` como `9` ("art. 85°" → "859"),
  30 de 32 pérdidas. #5 (tabla): CER 10,1 %, WER 26,8 %, recall 84,6 %; pierde dígitos sueltos del encabezado del RUC.
- **Lección:** el CER bajo esconde números de artículo corruptos; el recall de números es la cifra que importa aquí.
- **Pendiente:** el reporte no mide el orden de lectura en columnas (#3, #4); decidir cómo tratar `°` antes del chunking.
