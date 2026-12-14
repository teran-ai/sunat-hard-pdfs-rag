# Experimento exp-ocr-round2

Generado el 2026-12-14 con `python -m scripts.exp_ocr_round2` (Tesseract 5.4.0.20240606, `spa`, 200 dpi). **No editar a mano.** Una sola corrida; el tiempo varía entre corridas.
Nada de esto está adoptado por defecto.

## 1. Encabezados del RUC en el #5 (fondo gris)

Preprocesado solo en las páginas que pasan por OCR; la corrección del ° (adoptada) sigue activa en todas.
"Recuperados": de los dígitos de encabezado que se pierden sin preprocesado. "Pérdidas nuevas": números
del #5 que la opción pierde y antes no. El #2 es el control: su recall no debe bajar.

| Opción | Recall #5 | Encabezados recuperados | Pérdidas nuevas #5 | Recall #2 (control) | CER #5 | CER #2 | Tiempo/pág. #5 |
|---|---|---|---|---|---|---|---|
| Actual (sin preprocesado) | 92,3 % (96/104) | 0 de 8 | 0 | 94,3 % (116/123) | 10,1 % | 0,4 % | 1,71 s |
| Binarización Otsu | 89,4 % (93/104) | 0 de 8 | 3 | 92,7 % (114/123) | 10,5 % | 0,5 % | 1,50 s |
| Quitar fondo gris (> 150 → blanco) | 94,2 % (98/104) | 2 de 8 | 0 | 93,5 % (115/123) | 10,7 % | 0,4 % | 1,45 s |

## 2. Validación de la corrección del ° en un escaneado no visto (#1)

El #1 se rasterizó con la misma receta y semilla (20261214) en `data/scanned/validation/`. No se
indexa y la regla **no se ajusta** con este resultado: solo se mide.

| | Recall de números #1 | CER #1 |
|---|---|---|
| Sin corrección | 93,5 % (130/139) | 0,7 % |
| Con corrección | 96,4 % (134/139) | 0,6 % |

Reemplazos de la regla: **17** — correctas 16, **falsas 1**, indeterminadas 0. Correcta: el original dice "artículo N°"; falsa: el original dice "artículo N9" sin ° (como "artículo 119."); indeterminada: el original no permite decidirlo.
