@AGENTS.md

# web/ — public static site of the RAG

Next.js (App Router) + React + TypeScript (strict) + Tailwind, with `output: 'export'`: `pnpm build` writes `out/`, deployed
on Vercel by hand with `pnpm dlx vercel --prod` from `web/` (a merge does not deploy). No server at runtime. Same stack, logo and menu as peru-university-regulations-rag; its own palette and type (`README.md`). Plan
and decisions: `../docs/plan-web-site.md`.

## Commands (from web/)
- `pnpm dev` · `pnpm build` (also validates every JSON in `data/`) · `pnpm preview` (serves `out/`)
- `pnpm typecheck` · `pnpm lint` · `pnpm test` (one file: `pnpm vitest run src/path/file.test.ts`)
- Data: `.venv/Scripts/python -m scripts.export_web` from the repo root. Never edit `data/*.json` by hand.

## Architecture
- `src/app/`: thin routes that load data and render a feature. Spanish route names.
- `src/features/<feature>/`: `components/`, `model.ts` (pure) and `index.ts` (public API): `overview`, `hard-pdfs`,
  `questions`, `evaluation`, `experiments`, `pipeline`.
- `src/shared/`: `data/` (zod contract and loader, the only code that reads `data/`), `ui/`, `lib/`, `config/`.
- `app → features → shared`. A feature imports another one only through its `index.ts`.

## Rules
- No figure written by hand: every one comes from `data/`.
- The three sets are never added up, not even as filter counts. Of the blind set, only what `evaluation.json` has.
- Text of passages and answers only through `shared/ui/RichText`: footnote marks as superscripts, never raw; no HTML.
- Every passage links to its official PDF. The scans are synthetic: say so wherever one is shown.
- Data is read at build time in Server Components through `@/shared/data`. No `fetch`, API routes, server actions, cookies
  or middleware. Dynamic routes export `generateStaticParams` and `dynamicParams = false`.
- Client components only for interaction, at the smallest leaf, with only the light data they need.
- User-facing text in Spanish; code, comments and commits in English.
- Colors only from the tokens of `src/app/globals.css`. AA contrast, visible focus, status never by color alone.

## Definition of done
`pnpm typecheck`, `pnpm lint`, `pnpm test` and `pnpm build` pass; pages checked at 390 px and 1280 px, dark and light.
