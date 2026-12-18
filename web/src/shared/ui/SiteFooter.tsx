import Link from "next/link";
import type { ReactNode } from "react";

import { nav, site } from "@/shared/config/site";

import { Container, ExternalLink, formatDate } from "./index";
import { Logo } from "./Logo";

function ColumnTitle({ children }: { children: ReactNode }) {
  return <h2 className="eyebrow text-[0.68rem]">{children}</h2>;
}

/** Site footer: the TERÁN signature first, then the site's map and what the data is. */
export function SiteFooter({ generatedOn, commit }: { generatedOn: string; commit: string }) {
  const year = generatedOn.slice(0, 4);
  return (
    <footer className="border-line bg-sunken/70 relative isolate mt-10 overflow-hidden border-t">
      <div
        aria-hidden="true"
        className="via-accent/70 absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent to-transparent"
      />
      <div
        aria-hidden="true"
        className="bg-brand/10 pointer-events-none absolute -bottom-72 left-1/4 -z-10 size-[34rem] rounded-full blur-3xl"
      />

      <Container className="pt-16 pb-8">
        <div className="grid gap-12 sm:grid-cols-2 lg:grid-cols-12 lg:gap-8">
          {/* Signature */}
          <div className="sm:col-span-2 lg:col-span-5">
            <a
              href={site.portfolioUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="text-fg inline-block transition-opacity hover:opacity-80"
            >
              <Logo
                variant="lockup"
                title={`TERÁN, portafolio de ${site.author}`}
                className="h-9 w-auto"
              />
              <span className="sr-only"> (se abre en una pestaña nueva)</span>
            </a>
            <p className="text-muted mt-5 max-w-sm leading-relaxed">
              Proyecto de {site.author}: un RAG 100&nbsp;% local sobre PDF difíciles, evaluado a
              mano y publicado como sitio estático.
            </p>
            <a
              href={site.portfolioUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="group border-line-strong hover:border-fg mt-6 inline-flex items-center gap-2 rounded-full border px-4 py-2 text-sm font-medium transition"
            >
              Ver más proyectos
              <span aria-hidden="true" className="transition-transform group-hover:translate-x-0.5">
                ↗
              </span>
              <span className="sr-only"> (se abre en una pestaña nueva)</span>
            </a>
          </div>

          {/* The site */}
          <nav aria-labelledby="pie-sitio" className="lg:col-span-3">
            <ColumnTitle>
              <span id="pie-sitio">El sitio</span>
            </ColumnTitle>
            <ul className="mt-4 grid gap-2.5 text-sm">
              {nav.map((item) => (
                <li key={item.href}>
                  <Link href={item.href} className="text-muted hover:text-fg transition-colors">
                    {item.label}
                  </Link>
                </li>
              ))}
              <li>
                <Link
                  href="/pipeline/#corpus"
                  className="text-muted hover:text-fg transition-colors"
                >
                  Documentos y fuentes oficiales
                </Link>
              </li>
              {site.repoPublic && (
                <li>
                  <ExternalLink href={site.repoUrl}>Código en GitHub</ExternalLink>
                </li>
              )}
            </ul>
          </nav>

          {/* What the data is */}
          <div className="lg:col-span-4">
            <ColumnTitle>Sobre los datos</ColumnTitle>
            <dl className="mt-4 grid gap-3 text-sm">
              <div>
                <dt className="text-muted">Respuestas</dt>
                <dd>Pregeneradas en local con Ollama, sin APIs externas</dd>
              </div>
              <div>
                <dt className="text-muted">Datos exportados el</dt>
                <dd>
                  {formatDate(generatedOn)} ·{" "}
                  <span className="font-mono text-xs">commit {commit.slice(0, 7)}</span>
                </dd>
              </div>
              <div>
                <dt className="text-muted">Uso</dt>
                <dd>
                  No es un sitio oficial de la SUNAT. Información referencial basada en documentos
                  públicos; verifica siempre el texto oficial vigente.
                </dd>
              </div>
            </dl>
          </div>
        </div>

        <div className="border-line text-muted mt-14 flex flex-col-reverse gap-4 border-t pt-6 text-sm sm:flex-row sm:items-center sm:justify-between">
          <p>
            © {year} {site.author}. Diseñado y desarrollado con Next.js.
          </p>
          <a
            href="#top"
            className="group hover:text-fg inline-flex items-center gap-2 self-start transition-colors sm:self-auto"
          >
            Volver arriba
            <span
              aria-hidden="true"
              className="border-line group-hover:border-line-strong grid size-8 place-content-center rounded-full border transition-[transform,border-color] group-hover:-translate-y-0.5"
            >
              <Logo variant="symbol" className="text-fg h-3 w-auto" />
            </span>
          </a>
        </div>
      </Container>
    </footer>
  );
}
