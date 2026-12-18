import Link from "next/link";
import type { CSSProperties, ReactNode } from "react";

import type { Chunk, CorpusDoc, Question, Retrieved } from "@/shared/data/schema";
import { CHECK_LABELS, LAYER_LABELS, SET_LABELS, TYPE_LABELS } from "@/shared/lib/labels";
import { Card, Chevron, ExternalLink, Section, Tag, VerdictBadge, cx } from "@/shared/ui";
import { AnswerText, Inline, PassageText } from "@/shared/ui/RichText";

type Neighbor = Pick<Question, "key" | "id" | "set">;
type Props = {
  question: Question;
  chunks: Record<string, Chunk>;
  corpus: CorpusDoc[];
  prev?: Neighbor;
  next?: Neighbor;
};

const anchor = (chunkId: string) => `fragmento-${chunkId}`;
const bare = (citation: string) => citation.replace(/^\(|\)$/g, "");

function SideCard({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="rounded-card border-line bg-surface shadow-card border p-5">
      <h2 className="eyebrow text-[0.68rem]">{title}</h2>
      <div className="mt-3 text-sm leading-relaxed">{children}</div>
    </div>
  );
}

function Passage({
  r,
  chunk: c,
  doc,
  topScore,
}: {
  r: Retrieved;
  chunk: Chunk;
  doc?: CorpusDoc;
  topScore: number;
}) {
  return (
    <li
      id={anchor(r.chunk_id)}
      className={cx(
        "chunk rounded-card bg-surface shadow-card scroll-mt-36 border",
        r.cited ? "border-accent/50" : "border-line",
        r.extra && "border-dashed",
      )}
    >
      <details open={r.cited} className="group">
        <summary className="grid cursor-pointer list-none grid-cols-[2.75rem_1fr] gap-x-4 gap-y-2 p-4 sm:grid-cols-[3.25rem_1fr_11rem] sm:items-center sm:p-5">
          <span
            className={cx(
              "figure row-span-2 grid size-11 place-items-center rounded-xl text-lg sm:row-span-1 sm:size-12",
              r.cited ? "bg-accent text-accent-fg" : "bg-sunken text-muted",
            )}
          >
            <span className="sr-only">Puesto </span>
            {r.rank}
          </span>
          <span className="min-w-0">
            <span className="flex flex-wrap items-center gap-2">
              <span className="font-medium">{bare(c.citation)}</span>
              {r.cited && <Tag tone="accent">Citado</Tag>}
              {r.extra && <Tag>Extra</Tag>}
              {c.ocr && <Tag>OCR</Tag>}
              {c.kind === "table" && <Tag>Tabla</Tag>}
            </span>
            <span className="text-muted mt-1 block text-sm break-words">
              <Inline text={c.route} />
            </span>
          </span>
          <span className="col-start-2 flex items-center gap-3 sm:col-start-auto">
            <span
              aria-hidden="true"
              className="bg-sunken h-1.5 flex-1 overflow-hidden rounded-full"
            >
              <span
                className={cx(
                  "block h-full rounded-full",
                  r.cited ? "bg-accent" : "bg-line-strong",
                )}
                style={{ width: `${Math.max(2, (r.score / topScore) * 100)}%` }}
              />
            </span>
            <span className="text-muted w-12 text-right font-mono text-xs">
              <span className="sr-only">Puntaje </span>
              {r.score.toFixed(3)}
            </span>
            <Chevron className="transition-transform group-open:rotate-180" />
          </span>
        </summary>
        <div className="border-line border-t px-5 pt-4 pb-5 sm:pl-[5.5rem]">
          <PassageText text={r.excerpt ?? c.text} />
          <p className="mt-4 text-sm">
            <ExternalLink href={c.url}>Ver en el PDF oficial</ExternalLink>
            <span className="text-muted">
              {" "}
              · {doc?.title}
              {c.excerpt && " · extracto de la guía"}
              {c.ocr && " · texto leído por OCR de un escaneado de prueba"}
            </span>
          </p>
        </div>
      </details>
    </li>
  );
}

function NeighborLink({
  to,
  label,
  right = false,
}: {
  to: Neighbor;
  label: string;
  right?: boolean;
}) {
  return (
    <Link
      href={`/preguntas/${to.key}/`}
      className={cx(
        "rounded-card border-line bg-surface shadow-card hover:border-line-strong border p-5 transition hover:-translate-y-0.5",
        right && "text-right sm:col-start-2",
      )}
    >
      <span className="eyebrow text-[0.68rem]">{label}</span>
      <span className="mt-1 block font-medium">
        Q{to.id} · {SET_LABELS[to.set]}
      </span>
    </Link>
  );
}

export function QuestionDetail({ question: q, chunks, corpus, prev, next }: Props) {
  const docs = new Map(corpus.map((d) => [d.doc_id, d]));
  const topScore = Math.max(...q.retrieved.map((r) => r.score), 0.0001);
  const rank = new Map(q.retrieved.map((r) => [r.chunk_id, r.rank]));
  const citations = [...q.citations].sort((a, b) => rank.get(a.chunk_id)! - rank.get(b.chunk_id)!);
  const missing = new Set(q.checks.sources_not_retrieved);
  const failed = [...new Set(q.checks.failed.map((name) => CHECK_LABELS[name] ?? name))];

  return (
    <article>
      <nav aria-label="Ruta" className="mb-6 text-sm">
        <Link href="/preguntas/" className="text-muted hover:text-fg transition-colors">
          <span aria-hidden="true">← </span>Todas las preguntas
        </Link>
      </nav>

      <header className="border-line mb-10 border-b pb-10">
        <p className="eyebrow rise">
          Q{q.id} · {SET_LABELS[q.set]}
        </p>
        <h1
          className="rise mt-4 max-w-4xl text-2xl leading-snug font-semibold text-balance sm:text-[2rem]"
          style={{ "--i": 1 } as CSSProperties}
        >
          {q.question}
        </h1>
        <div
          className="rise mt-6 flex flex-wrap items-center gap-2"
          style={{ "--i": 2 } as CSSProperties}
        >
          <VerdictBadge verdict={q.verdict} />
          <Tag>{TYPE_LABELS[q.type]}</Tag>
          {q.layer && <Tag>Capa: {LAYER_LABELS[q.layer]}</Tag>}
        </div>
      </header>

      <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_19rem]">
        <div className="grid min-w-0 content-start gap-6">
          <section
            aria-labelledby="respuesta-titulo"
            className="rounded-card border-line bg-surface shadow-card relative overflow-hidden border p-5 sm:p-8"
          >
            <span aria-hidden="true" className="bg-accent absolute inset-x-0 top-0 h-0.5" />
            <h2 id="respuesta-titulo" className="eyebrow">
              Respuesta del sistema
            </h2>
            <div className="mt-5">
              <AnswerText text={q.answer} refs={citations} href={(id) => `#${anchor(id)}`} />
            </div>
          </section>

          {q.note && (
            <section
              aria-labelledby="nota-titulo"
              className={cx(
                "rounded-card border p-5 sm:p-6",
                q.verdict === "fail"
                  ? "border-fail/40 bg-fail-soft"
                  : "border-partial/40 bg-partial-soft",
              )}
            >
              <h2 id="nota-titulo" className="font-semibold">
                {`Qué falló${q.layer ? `: ${LAYER_LABELS[q.layer].toLowerCase()}` : ""}`}
              </h2>
              <p className="mt-2 text-sm leading-relaxed">{q.note}</p>
            </section>
          )}

          <Card>
            <h2 className="eyebrow">Respuesta esperada</h2>
            <p className="mt-3 leading-relaxed">{q.expected_answer}</p>
            {q.evidence && (
              <p className="border-line text-muted mt-4 border-t pt-4 text-sm leading-relaxed break-words">
                <span className="text-fg font-medium">Evidencia: </span>
                <Inline text={q.evidence} />
              </p>
            )}
          </Card>
        </div>

        <aside className="grid content-start gap-4" aria-label="Resumen de la evaluación">
          <SideCard title={`Citas (${citations.length})`}>
            {citations.length ? (
              <ul className="grid gap-3">
                {citations.map((c) => (
                  <li key={c.chunk_id}>
                    <ExternalLink href={c.url}>{bare(c.citation)}</ExternalLink>
                    <a
                      href={`#${anchor(c.chunk_id)}`}
                      className="text-muted hover:text-fg mt-0.5 block w-fit text-xs underline-offset-4 hover:underline"
                    >
                      Fragmento del puesto {rank.get(c.chunk_id)}
                    </a>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-muted">La respuesta no cita ningún fragmento.</p>
            )}
          </SideCard>
          <SideCard title="Fuentes esperadas">
            {q.expected_sources.length ? (
              <ul className="grid gap-2">
                {q.expected_sources.map((s) => (
                  <li key={s} className="flex items-start gap-2">
                    <span aria-hidden="true" className={missing.has(s) ? "text-fail" : "text-ok"}>
                      {missing.has(s) ? "✕" : "✓"}
                    </span>
                    <span>
                      {s}
                      <span className="text-muted block text-xs">
                        {missing.has(s)
                          ? "no llegó al contexto"
                          : "en el contexto, según el control automático"}
                      </span>
                    </span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-muted">Ninguna: los documentos no cubren la pregunta.</p>
            )}
          </SideCard>
          <SideCard title="Controles automáticos">
            {failed.length ? (
              <ul className="grid gap-1.5">
                {failed.map((label) => (
                  <li key={label} className="flex items-start gap-2">
                    <span aria-hidden="true" className="text-fail">
                      ✕
                    </span>
                    {label}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-ok">✓ Todos pasan</p>
            )}
            <p className="text-muted mt-2 text-xs">
              Solo orientan y pueden equivocarse. El veredicto se pone a mano.
            </p>
          </SideCard>
        </aside>
      </div>

      <Section
        id="fragmentos"
        eyebrow={`${q.retrieved.length} fragmentos`}
        title={
          <>
            Lo que recibió <em>el modelo</em>
          </>
        }
        lead="En el orden en que llegaron, con el puntaje del reranker. La barra compara cada puntaje con el más alto. De las guías se publica solo un extracto."
      >
        <ol className="grid gap-3">
          {q.retrieved.map((r) => {
            const c = chunks[r.chunk_id];
            return (
              <Passage
                key={r.chunk_id}
                r={r}
                chunk={c}
                doc={docs.get(c.doc_id)}
                topScore={topScore}
              />
            );
          })}
        </ol>
      </Section>

      <nav aria-label="Otras preguntas" className="mt-16 grid gap-4 sm:grid-cols-2">
        {prev && <NeighborLink to={prev} label="← Anterior" />}
        {next && <NeighborLink to={next} label="Siguiente →" right />}
      </nav>
    </article>
  );
}
