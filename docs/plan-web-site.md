# Plan: sitio público en Next.js (`web/`)

Rama `web/site` desde `main` (PR #26 ya fusionado). Sitio estático: los datos se leen de `web/data/*.json` en el build, validados con zod. Ninguna cifra escrita a mano.

## Páginas
1. **Inicio `/`**: qué es, cifras de los 3 sets en tarjetas separadas, sin total, y «¿en qué capa se pierde la respuesta?»: extracción → fragmentación → recuperación → generación, con los fallos de dev y demo por separado (el ciego no tiene capas).
2. **PDF difíciles `/pdf-dificiles/`**: caso estrella arriba (Q11 de los dos sets: fila original, fila del OCR sin cabecera, celda correcta marcada y respuesta del sistema). Debajo, 5 tarjetas: problema, arreglo, antes → después y validación, incluidos los arreglos que no subieron el puntaje. El caso estrella se presenta como no resuelto.
3. **Preguntas `/preguntas/` y `/preguntas/dev-11/`**: buscador y filtros por set, veredicto, tipo y capa. Detalle: respuesta, citas con enlace al PDF (`#page=`), fragmentos (puesto, puntaje, citado), veredicto, nota, capa y respuesta esperada.
4. **Evaluación `/evaluacion/`**: un bloque por set con su advertencia, tabla por tipo y por capa. Del ciego: cifras y la frase sobre B3 del README, ya aprobada.
5. **Experimentos `/experimentos/`**: adoptados y descartados, con antes → después y causa.
6. **Pipeline `/pipeline/`**: del PDF a la respuesta, con modelos y parámetros de `meta.json`, corpus con enlaces y límites.

## Reglas comunes
- **Aviso fijo** bajo la cabecera de todas las páginas: respuestas pregeneradas en local; no se pueden hacer preguntas propias.
- **Notas al pie:** `[^30.18]` sale como superíndice pequeño, también en tablas y rutas; su definición, como nota al final del fragmento. Un test recorre todos los textos y falla si queda una marca cruda.
- **Extractos de guías:** siempre con «Ver en el PDF oficial». Terminan en «…» si el texto sigue; 7 de los 28 centrados en la evidencia acaban donde acaba el fragmento y no lo llevan.
- **Tablas:** el Markdown se dibuja como tabla con scroll propio; si el extracto la corta, se muestra como texto. Nunca se inserta HTML.
- **Diseño:** español, móvil primero (390 px), claro y oscuro, contraste AA, foco visible, estados con icono y palabra.

## Qué se reutiliza del proyecto 1
- **Tal cual:** configuración y versiones, `globals.css` (sin los puntos del mapa), Logo, BrandMark, CountUp, SiteNav, ThemeToggle, ThemeScript, PageTransition y `brand/`.
- **Se adapta:** SiteFooter y `site.ts` (textos y enlaces), layout, esquema y carga de datos, etiquetas, explorador, detalle, evaluación, pipeline, imagen para compartir y README (inglés y español).
- **Nuevo:** `features/hard-pdfs`, `features/experiments`, diagrama de capas, y el componente de texto con notas y tablas.
- **Fuera:** PeruMap, `peru-dots`, pares de vocabulario y todo lo de universidades.
- **Motivo propio (rama `web/visual`):** la celosía andina queda como firma del proyecto 1; aquí, cuadrícula de cronograma, el escáner en la portada, el visor de rayos X en el caso estrella y un pictograma por problema; paleta Gaceta (tinta, papel y turquesa TERÁN; el rojo solo para fallos), tipografía Bricolage Grotesque, Onest y Martian Mono. Detalle en `web/README.es.md`.

## Commits
1. Este plan. 2. `.gitignore`: `lib/` → `/lib/` (hoy ignora `web/src/shared/lib/`). 3. Base y marca. 4. Datos: esquema, carga y tests. 5. Texto con notas y tablas. 6–11. Una página por commit. 12. Imagen para compartir. 13. README y `CLAUDE.md`.
- **Tests:** contrato y coherencia de los datos, filtros, citas, notas, tablas, explorador, caso estrella y sets sin sumar.
- **Cierre:** `typecheck`, `lint`, `test` y `build` en verde, y revisión a 390 y 1280 px en ambos temas. Sin push.

## Decidido (Carlos, 18/12/2026)
- **Enlace a GitHub:** oculto (`repoPublic: false`) hasta que el repo sea público, el día del despliegue.
- **Nombre y dirección:** «RAG de PDF difíciles de la SUNAT», `rag-sunat-pdf.vercel.app`. El pie aclara que no es un sitio oficial de la SUNAT.
- **Orden:** la página «PDF difíciles» va primero y Carlos la revisa antes de seguir con las demás.
