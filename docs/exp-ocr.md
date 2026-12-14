# Experimento exp-ocr: el ° y las opciones de Tesseract

Generado el 2026-12-14 con `python -m scripts.exp_ocr` (Tesseract 5.4.0.20240606, `spa`, 200 dpi base). **No editar a mano.**
Mide cada opción sobre los escaneados sintéticos frente al texto del original oficial. Una sola corrida;
el tiempo es solo el de Tesseract y varía entre corridas. Ninguna opción está adoptada por defecto.

| Opción | Recall números #2 | Recall números #5 | CER #2 | CER #5 | Tiempo/pág. |
|---|---|---|---|---|---|
| Actual (1x, psm 3 por defecto, sin corrección) | 74,0 % (91/123) | 92,3 % (96/104) | 0,4 % | 10,1 % | 1,36 s |
| a) Imagen escalada 2x | 73,2 % (90/123) | 81,7 % (85/104) | 0,4 % | 9,7 % | 2,38 s |
| b) --psm 4 | 74,0 % (91/123) | 91,3 % (95/104) | 0,4 % | 9,4 % | 1,25 s |
| b) --psm 6 | 74,0 % (91/123) | 90,4 % (94/104) | 0,4 % | 9,7 % | 1,20 s |
| c) Corrección de ° tras "artículo" | 94,3 % (116/123) | 92,3 % (96/104) | 0,4 % | 10,1 % | 1,25 s |

## Regla de la opción c: 0 cambios sobre los originales digitales

| Original | Reemplazos | ¿Cuenta para la regla? |
|---|---|---|
| #2 | 0 | sí |
| #5 | 0 | sí |
| #1 | 1 | no, solo informativo |
| #7 | 0 | no, solo informativo |

**Resultado:** cumple (0 cambios en #2 y #5).

**Aviso:** en otros originales digitales la regla sí cambia algo (#1: 1). Son números de artículo escritos sin °: si ese documento pasara por OCR, la corrección los rompería.
