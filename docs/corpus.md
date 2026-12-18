# Corpus: Régimen MYPE Tributario (RMT)

**Vigente al 14/12/2026 (congelado).**

- **Tema único:** Régimen MYPE Tributario del Impuesto a la Renta (RMT). No se mezcla con el Nuevo RUS, el RER ni otros temas.
- **Fuentes:** solo sitios oficiales: sunat.gob.pe, renta.sunat.gob.pe, gob.pe/sunat y la copia de El Peruano que publica el Congreso.
- **Números de página:** son los del PDF (empiezan en 1), no los que aparecen impresos en el documento.
- **Capa de texto:** se comprobó con pypdf/pdfplumber el 14/12/2026, sobre los archivos originales.

## Corpus indexable

| # | Título | URL oficial | Págs. | Dificultad | ¿Capa de texto? (comprobado) | Vigencia | Para qué sirve |
|---|---|---|---|---|---|---|---|
| 1 | D. Leg. 1269, crea el RMT (versión SUNAT) | https://ww3.sunat.gob.pe/legislacion/mypeIR/dl1269.pdf | 11 | texto limpio + tabla pequeña (tasas, p. 4) | sí | Vigente; texto actualizado en ago-2023 | Norma base: quién entra al RMT, tasas, pagos a cuenta y libros |
| 2 | D.S. 403-2016-EF, Reglamento del RMT, **versión escaneada** | Original: https://www.sunat.gob.pe/legislacion/mypeIR/r-dl1269.pdf | 9 | **escaneado** (rasterizado por nosotros) | no (en la versión indexada) | Vigente desde 1-1-2017 | Suspensión de pagos a cuenta, acogimiento, coeficiente |
| 4 | R.S. 386-2025/SUNAT, cronograma de la Renta Anual 2025 (El Peruano) | https://renta.sunat.gob.pe/sites/default/files/inline-files/RS%20386-2025-SUNAT.pdf | 3 | **columnas + tabla** dentro de una columna (p. 3) | sí, pero la tabla sale mezclada con el texto vecino | Ejercicio 2025, se declara en 2026 | "¿Hasta cuándo declaro?" |
| 5 | R.S. 281-2022/SUNAT, Anexo I: cronograma de obligaciones mensuales, **versión escaneada** | Original: https://www.sunat.gob.pe/legislacion/superin/2022/anexo1-281-2022.pdf | 1 | **tabla** ancha + **escaneado** (rasterizado por nosotros) | no (en la versión indexada) | Es la base del cronograma mensual 2026 | Vencimiento de la declaración mensual (formulario 621) |
| 6 | Carpeta tributaria para nuevos inscritos – RMT | https://cdn.www.gob.pe/uploads/document/file/1733675/363257-remype-tributario.pdf?v=1750795446 | 20 | **tablas** + **pantallazos** (pp. 7–11 son casi solo imagen) | parcial | Publicada en mar-2025 | Guía práctica: tasas, libros, infracciones, paso a paso |
| 7 | Cartilla de instrucciones Rentas de 3.ª categoría 2025 | https://renta.sunat.gob.pe/sites/default/files/inline-files/cartilla%20Instrucciones%20Empresa%202025.pdf | 72 | **muchas tablas** (límites de gastos, depreciación, tasas en p. 63) | sí | Renta Anual 2025 (mar-2026) | "¿Cuánto puedo deducir?" |
| 8 | Caso práctico RMT (Renta Anual) | https://renta.sunat.gob.pe/sites/default/files/inline-files/Caso%20practico%20RMT1.pdf | 20 | tablas numéricas en todas las páginas, 2 columnas en p. 18 | sí | ene-2026 | Cálculo completo, sirve como referencia para respuestas numéricas |

Página de gob.pe que publica el #6: https://www.gob.pe/institucion/sunat/informes-publicaciones/363257-carpeta-tributaria-para-nuevos-inscritos-regimen-mype-tributario

## Fuera del índice

| # | Título | URL oficial | Rol |
|---|---|---|---|
| 2-GT | Reglamento del RMT, original digital | https://www.sunat.gob.pe/legislacion/mypeIR/r-dl1269.pdf | Ground truth para medir el OCR del #2 |
| 5-GT | Anexo I de la R.S. 281-2022, original digital | https://www.sunat.gob.pe/legislacion/superin/2022/anexo1-281-2022.pdf | Ground truth para medir el OCR del #5 |
| 3 | D. Leg. 1269, tal como salió en El Peruano (copia del Congreso), 4 págs. | https://www.leyes.congreso.gob.pe/Documentos/DecretosLegislativos/01269.pdf | Fixture de prueba del cargador (columnas); no se indexa |

## Decisiones

1. **Los escaneados son sintéticos (#2 y #5).**
   - *Cómo:* `scripts/make_scans.py` rasteriza los originales oficiales a 200 dpi, con ruido, desenfoque leve y una rotación de hasta ±0,8° por página. La semilla es fija, así que siempre salen iguales.
   - *Qué se indexa:* solo la versión escaneada. El original se guarda únicamente como ground truth.
   - *Por qué:* de más de 25 PDFs oficiales del RMT revisados, todos los vigentes tienen capa de texto. Los únicos escaneados reales que aparecieron son leyes antiguas, derogadas o de otro tema. Al rasterizar documentos vigentes conservamos el texto exacto, así que podemos medir el OCR (CER/WER) contra una referencia conocida.
   - *Estado:* generados en `data/scanned/`, sin versionar. El #1 también tiene una versión escaneada, solo para validar las correcciones del OCR; no se indexa.

2. **El #3 queda como fixture del cargador, no del índice.**
   - Su contenido es el mismo que el del #1. Si se indexaran los dos, habría chunks duplicados que sesgarían la recuperación.
   - Su maquetación a columnas del diario sí sirve para probar el cargador de forma aislada.

3. **Se excluye la Ley 30056, que era el #9 del borrador.**
   - Es un escaneado real, pero la Ley 32353 (2025) derogó sus arts. 10–19 y 23, y casi no tiene relación con el RMT.
   - Agregaba dificultad sin aportar respuestas útiles.

4. **El corpus queda congelado como "vigente al 14/12/2026".**
   - Los documentos #4 y #7 corresponden al ejercicio 2025.
   - Si SUNAT publica antes del 21/12/2026 los cronogramas para 2027, se revisan el #4 y el #5. Si no, el corpus no se toca y las preguntas se responden con esta foto.

5. **Los PDFs no se versionan.**
   - Se descargan a `data/raw/`, que está en `.gitignore`, con `python -m scripts.download`.
   - Los enlaces, nombres de archivo y SHA-256 (fijados el 14/12/2026) están en `src/corpus.py`. Una descarga cuyo
     SHA-256 no coincide no se escribe: significa que el emisor cambió el archivo.

## Preguntas de ejemplo: BORRADOR – sin verificar

> Las respuestas salen de una revisión automática del texto extraído. Falta revisarlas a mano contra el PDF antes de usarlas como gold set.

| # | Pregunta | Documento y página | Respuesta esperada |
|---|---|---|---|
| Q1 | Mi renta neta anual en el RMT fue S/ 100 000 (UIT 2025 = S/ 5 350). ¿Cuánto impuesto pago? | #1 p. 4; #7 p. 63 | 10 % de 80 250 + 29,5 % de 19 750 = S/ 13 851,25 |
| Q2 | Mis ingresos netos del año no superan 300 UIT. ¿Qué tasa aplico en los pagos a cuenta mensuales? ¿Y si los superan? | #6 p. 3 | 1 %; si los superan (hasta 1700 UIT), coeficiente o 1,5 % |
| Q3 | Soy MYPE dentro de la Ley 31940 y mi RUC termina en 3. ¿Hasta cuándo declaro la Renta Anual 2025? | #4 p. 3 | 1 de junio de 2026 |
| Q4 | Mi RUC termina en 6. ¿Cuándo vence la declaración mensual de enero? | #5 p. 1 (escaneado) | 15.º día hábil de febrero |
| Q5 | Facturo unas 400 UIT al año en el RMT. ¿Qué libros contables debo llevar? | #6 p. 14 | Registro de Ventas, Registro de Compras, Libro Diario y Libro Mayor |
