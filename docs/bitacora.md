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

## Lunes 14/12 (tarde) · exp-ocr, rama `exp/ocr-fixes`

- **Métrica corregida:** un decimal del OCR ("0,1") cuenta solo si el original lo tiene. Recall #5: 84,6 % → 92,3 %;
  #2 sigue en 74,0 %. Los 8 que faltan en #5 son encabezados del RUC que Tesseract no lee.
- **exp-ocr** (`docs/exp-ocr.md`, una corrida): a) 2x empeora (#5 81,7 %, el doble de tiempo); b) psm 4/6 no cambia
  #2 y baja #5 a 91,3 / 90,4 %; c) corrección de `9`/`%` tras "artículo": #2 74,0 % → **94,3 %**, 0 cambios en los
  originales de #2 y #5. Riesgo: cambia "artículo 119." en el original de #1.
- **Decisión pendiente (usuario):** nada adoptado; todo sigue apagado en `src/config.py`.
- **Tablas:** CSV de pdfplumber en `data/processed/tables/` para revisar a mano; #6 p. 14 da 0 tablas (es una lista).
