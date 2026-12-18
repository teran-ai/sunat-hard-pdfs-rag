# Sitio público

[English version](README.md) · [README del proyecto](../README.es.md)

Sitio estático del RAG sobre PDF difíciles de la SUNAT: las preguntas de evaluación con sus respuestas, citas, fragmentos
recuperados y veredicto, y en qué capa se perdió cada fallo.

Las respuestas se generaron antes, con el RAG corriendo en local. Aquí no se consulta ningún modelo y no hay backend, base
de datos ni variables de entorno.

## Páginas

| Ruta | Contenido |
|---|---|
| `/` | Qué es, las cifras de los tres sets por separado y en qué capa se pierde cada respuesta |
| `/pdf-dificiles/` | El cronograma escaneado (Q11 de los dos sets) y cada problema de lectura, antes y después |
| `/preguntas/` | Las 40 preguntas, con búsqueda y filtros por set, veredicto, tipo y capa del fallo |
| `/preguntas/[key]/` | Una pregunta (`dev-11`, `demo-11`): respuesta, citas, fragmentos, veredicto y nota |
| `/evaluacion/` | Los tres sets, cada uno con su advertencia, por tipo y por capa |
| `/experimentos/` | Los cambios probados, adoptados y descartados, con su causa |
| `/pipeline/` | Del PDF a la respuesta, con modelos, parámetros y documentos |

## Inicio rápido

Node.js 24 y pnpm 11. No hacen falta Python, Ollama ni una GPU. El build descarga las tipografías de Google Fonts, así que
necesita conexión.

```bash
cd web
pnpm install
pnpm dev          # http://localhost:3000
```

| Comando | Qué hace |
|---|---|
| `pnpm build` | Valida `data/` y escribe el sitio en `out/` |
| `pnpm preview` | Sirve `out/` en local (primero `pnpm build`) |
| `pnpm typecheck` · `pnpm lint` · `pnpm test` | Tipos, ESLint y Vitest |

## Datos

`data/*.json` lo escribe `scripts/export_web.py` desde los Excel calificados, sin LLM. **Nunca se edita a mano.** Desde la
raíz del repo:

```bash
.venv/Scripts/python -m scripts.export_web          # escribe web/data/
.venv/Scripts/python -m scripts.export_web --check  # solo comprueba
```

- **Contrato:** `src/shared/data/schema.ts` refleja lo que escribe el exportador; los dos se cambian juntos. Si un archivo no
  lo cumple, o los datos no cuadran entre sí, falla el build.
- **Set ciego:** solo sus cifras y la frase sobre B3 del README. Los tres sets nunca se suman.
- **Guías:** extractos de hasta 300 caracteres con enlace al PDF oficial. Las normas van completas.
- **Escaneados:** son de prueba, hechos desde el PDF oficial. El sitio lo dice donde aparecen.

## Identidad visual

El mismo logo y menú del primer proyecto; colores, tipografía y motivo propios, sacados del tema de este RAG:

- **Paleta Gaceta:** tinta y papel (casi negro con un toque turquesa en oscuro; papel y tarjetas blancas en claro) y el
  turquesa TERÁN como único acento. El rojo significa respuesta fallida y nada más; las etiquetas de capa son neutras.
  Cada par de texto y fondo cumple WCAG AA (contrastes en `globals.css`). Los colores de estado son saturados; en
  oscuro, las tarjetas tienen un filo de luz arriba y una sombra honda, y un resplandor turquesa queda detrás del inicio
  de cada página.
- **Tipografía:** Bricolage Grotesque en títulos y cifras grandes, Onest para leer, Martian Mono (angostada a 87,5 %)
  para lo que leyó el OCR, los datos y las citas. Todas con `next/font`, servidas por el propio sitio.

- **Cuadrícula de cronograma** detrás de la portada (`.ledger-grid-ink`), en lugar de la celosía andina del primer
  proyecto.
- **El escáner** (portada, `ScannerStage`): el escaneado sintético del #5 descansa en perspectiva sobre un escritorio y lo
  cruza una luz; se encienden las cajas que encontró el OCR, se pierde la cabecera de dígitos y dos tarjetas siguen el
  caso hasta su respuesta equivocada. El bucle se pausa fuera de pantalla (`PlayOnView watch`). En el móvil, plano.
- **Rayos X** (`/pdf-dificiles/`, `ScanXRay`): al arrastrar la manija, o con las flechas sobre ella, se ve el escaneo
  como lo leyó el OCR: sus 84 fechas de `chunks.json`, con sus errores, y la cabecera vacía.
- **El escaneo** es la única imagen derivada de `data/`, rotulada como escaneado de prueba donde aparece;
  `.venv/Scripts/python -m scripts.export_web_scan` la vuelve a crear. Su cuadrícula está en
  `src/shared/scan/geometry.ts`, medida sobre sus píxeles.
- **Colores del escáner:** `scan` (ámbar, la luz y la manija) y `ocr` (lo que encontró el OCR, el turquesa del acento).
- **Veredictos:** un disco sólido con su ícono más la palabra; las barras de puntaje van en segmentos, con las cifras al
  lado.
- **Un pictograma por problema de PDF difícil** (`ProblemIllustration`), dibujos propios: sin cifras ni texto de los
  documentos.
- **Íconos** (`lucide-react`, `src/shared/ui/icons.tsx`): uno por cabecera de página, sección, set, capa, paso del pipeline y
  criterio de calificación, siempre en el mismo anillo turquesa con halo que los nodos del pipeline y siempre junto a las palabras que dicen lo mismo
  (ocultos para lectores de pantalla). Una capa tiene el mismo ícono en todo el sitio.
- **Movimiento fino:** las barras crecen al entrar en pantalla y brillan en oscuro, el disco de cada veredicto cae como un
  sello, las tarjetas que llevan a otra página se encienden al pasar el mouse, el botón principal tiene un destello y las
  palabras de acento de los títulos recorren un degradado una vez.
- El movimiento es solo CSS (líneas de tiempo de scroll donde el navegador las tiene). Con movimiento reducido, cada
  animación muestra su último cuadro.

## Imagen al compartir e iconos

`node scripts/brand-images.mjs` los vuelve a crear desde los datos, con los colores de `globals.css`. Necesita Google Chrome y conexión.

## Arquitectura

`src/app/` tiene las rutas, `src/features/` una carpeta por página y `src/shared/` los datos, el diseño y las funciones
puras. Dependencias: `app → features → shared`. Las reglas completas están en [`CLAUDE.md`](CLAUDE.md).

## Despliegue

Vercel, desde la línea de comandos y sin variables de entorno. Desde `web/`, con `main` al día:

```bash
pnpm dlx vercel --prod
```

El repo no está conectado a Vercel: el plan Hobby no despliega repos privados de una organización. Un merge a `main` no
actualiza el sitio hasta que se vuelva a correr el comando.

La dirección pública y `repoPublic`, que muestra el
enlace a GitHub en el pie, están en `src/shared/config/site.ts`. Hoy `repoPublic` es `false`: el repo es privado.

Los textos de `data/` pertenecen a sus emisores. Este no es un sitio oficial de la SUNAT.
