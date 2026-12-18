import Link from "next/link";
import type { CSSProperties } from "react";

import { starRows, type StarRow } from "@/features/hard-pdfs";
import type { SiteData } from "@/shared/data/load";
import { SETS, type Evaluation } from "@/shared/data/schema";
import { LAYER_LABELS, SET_LABELS } from "@/shared/lib/labels";
import { Card, Container, cx, Section, VerdictBadge } from "@/shared/ui";
import { CountUp } from "@/shared/ui/CountUp";
import { PageTransition } from "@/shared/ui/PageTransition";

import { lossesByLayer } from "../model";

const LAYER_DETAIL = {
  extraction: "El dato se pierde al leer el PDF.",
  chunking: "El dato queda partido entre dos fragmentos.",
  retrieval: "El fragmento correcto no llega al modelo.",
  generation: "El modelo lo recibe y aun así responde mal.",
};

const TALLY = [
  { key: "ok", one: "acierto", many: "aciertos", fill: "bg-ok-fill", text: "text-ok" },
  { key: "partial", one: "parcial", many: "parciales", fill: "bg-partial-fill", text: "text-partial" },
  { key: "fail", one: "fallo", many: "fallos", fill: "bg-fail-fill", text: "text-fail" },
] as const;

/** The star case in small: the dates survive the OCR, the digits that give them a meaning do not. */
function LostHeader({ row }: { row: StarRow }) {
  const cells = row.cells.filter((c) => /^\d/.test(c.digit));
  const expected = cells.find((c) => c.expected)!;
  const answered = cells.find((c) => c.answered)!;
  const line = (label: string, ocr: boolean) => (
    <div>
      <p className="text-muted text-xs">{label}</p>
      <div className="mt-2 grid grid-cols-6 gap-1 text-center font-mono text-[0.7rem] sm:text-xs">
        {cells.map((c) => (
          <span
            key={c.digit}
            className={cx(
              "rounded-t-md border px-0.5 py-1.5 whitespace-nowrap",
              ocr ? "border-fail/60 text-fail border-dashed" : "border-line-strong bg-sunken",
            )}
          >
            {ocr ? "?" : c.digit.replace(" y ", "·")}
          </span>
        ))}
        {cells.map((c) => (
          <span
            key={c.digit}
            className={cx(
              "border-line rounded-b-md border px-0.5 py-2",
              !ocr && c.expected && "border-ok/50 bg-ok-soft text-ok",
              ocr && c.answered && "border-fail/50 bg-fail-soft text-fail",
            )}
          >
            {ocr ? c.ocr.split(" ")[0] : c.original.split(" ")[0]}
          </span>
        ))}
      </div>
    </div>
  );
  return (
    <figure className="rounded-card border-line bg-surface shadow-lift border p-5 sm:p-6">
      <p className="text-sm leading-snug font-medium">{row.question.question}</p>
      <div aria-hidden="true" className="mt-5 grid gap-4">
        {line("PDF oficial: dígito del RUC y día hábil", false)}
        {line("Lo que leyó el OCR", true)}
      </div>
      <figcaption className="border-line text-muted mt-5 border-t pt-4 text-sm leading-relaxed">
        Al leer el escaneado de prueba se perdió la cabecera. El sistema respondió el día {parseInt(answered.ocr)}; era
        el {parseInt(expected.original)}.{" "}
        <Link href="/pdf-dificiles/" className="text-accent underline underline-offset-4">
          Ver el caso
        </Link>
      </figcaption>
    </figure>
  );
}

function SetCard({ id, result }: { id: keyof Evaluation; result: Evaluation[keyof Evaluation] }) {
  return (
    <Card className="flex h-full flex-col">
      <h3 className="eyebrow">{SET_LABELS[id]}</h3>
      <p className="figure mt-5 text-6xl">
        <CountUp value={result.ok} />
        <span className="text-muted ml-2 text-[0.45em] tracking-normal">de {result.questions}</span>
      </p>
      <p className="text-muted mt-1 text-sm">aciertos</p>
      <div aria-hidden="true" className="bg-sunken mt-5 flex h-2.5 gap-0.5 overflow-hidden rounded-full">
        {TALLY.map((t) =>
          result[t.key] ? (
            <span key={t.key} className={t.fill} style={{ width: `${(result[t.key] / result.questions) * 100}%` }} />
          ) : null,
        )}
      </div>
      <p className="mt-3 text-sm">
        {TALLY.slice(1).map((t, i) => (
          <span key={t.key}>
            {i > 0 && " · "}
            <span className={cx("font-medium", t.text)}>{result[t.key]}</span> {result[t.key] === 1 ? t.one : t.many}
          </span>
        ))}
      </p>
      <p className="text-muted mt-auto pt-5 text-sm leading-relaxed">{result.caveat}</p>
    </Card>
  );
}

function LayerLoss({ questions }: { questions: SiteData["questions"] }) {
  return (
    <ol className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
      {lossesByLayer(questions).map(({ layer, sets }, i) => (
        <li key={layer} className="relative">
          <Card className="flex h-full flex-col">
            <p className="text-bronze font-mono text-xs">{String(i + 1).padStart(2, "0")}</p>
            <h3 className="display mt-2 text-xl">{LAYER_LABELS[layer]}</h3>
            <p className="text-muted mt-2 text-sm leading-relaxed">{LAYER_DETAIL[layer]}</p>
            <dl className="mt-auto grid gap-4 pt-6">
              {SETS.map((set) => (
                <div key={set} className="border-line border-t pt-3">
                  <dt className="text-muted flex items-baseline justify-between gap-2 text-xs">
                    {SET_LABELS[set]}
                    <span className={cx("figure text-2xl", sets[set].length ? "text-fg" : "text-muted")}>
                      {sets[set].length}
                    </span>
                  </dt>
                  <dd className="mt-1.5 flex min-h-7 flex-wrap gap-1.5">
                    {sets[set].map((q) => (
                      <Link
                        key={q.key}
                        href={`/preguntas/${q.key}/`}
                        className="border-line bg-sunken hover:border-accent hover:text-accent rounded-md border px-2 py-1 font-mono text-xs transition-colors"
                      >
                        Q{q.id}
                        <span className="sr-only">, {SET_LABELS[set]}</span>
                      </Link>
                    ))}
                  </dd>
                </div>
              ))}
            </dl>
          </Card>
        </li>
      ))}
    </ol>
  );
}

export function Overview({ data }: { data: SiteData }) {
  const { evaluation, questions, hardPdfs } = data;
  const star = starRows(hardPdfs.star_case, questions).find((r) => r.cells.some((c) => c.answered));
  return (
    <PageTransition>
      <div className="border-line relative isolate overflow-hidden border-b">
        <div aria-hidden="true" className="andean-lattice-ink absolute inset-0 -z-10" />
        <Container className="grid items-center gap-x-12 gap-y-12 pt-14 pb-16 sm:pt-20 lg:grid-cols-[1.25fr_1fr] lg:pb-24">
          <div>
            <p className="eyebrow rise">RAG · 100 % local · evaluado a mano</p>
            <h1
              className="display rise mt-6 text-[2.35rem] text-balance sm:text-6xl"
              style={{ "--i": 1 } as CSSProperties}
            >
              Cuando el PDF es difícil, ¿dónde <em>se pierde la respuesta?</em>
            </h1>
            <p className="measure rise text-muted mt-6 text-lg leading-relaxed" style={{ "--i": 2 } as CSSProperties}>
              Un sistema que responde preguntas con documentos de la SUNAT sobre el Régimen MYPE Tributario: escaneados,
              páginas a columnas y tablas. Cita la página de cada dato y muestra también sus fallos.
            </p>
            <div className="rise mt-8 flex flex-wrap gap-3" style={{ "--i": 3 } as CSSProperties}>
              <Link
                href="/pdf-dificiles/"
                className="bg-accent text-accent-fg shadow-card hover:shadow-lift rounded-full px-6 py-3 font-medium transition"
              >
                Ver los PDF difíciles
              </Link>
              <Link
                href="/preguntas/"
                className="border-line-strong bg-surface/60 hover:border-fg rounded-full border px-6 py-3 font-medium transition"
              >
                Explorar las {questions.length} preguntas
              </Link>
            </div>
          </div>
          {star && (
            <div className="rise min-w-0" style={{ "--i": 2 } as CSSProperties}>
              <LostHeader row={star} />
            </div>
          )}
        </Container>
      </div>

      <Container className="pt-20 sm:pt-28">
        <Section
          id="cifras"
          eyebrow="Resultados"
          title={
            <>
              Tres sets, <em>sin sumarlos</em>
            </>
          }
          lead={
            <>
              Cada respuesta se calificó a mano contra el PDF oficial. Cada set mide algo distinto, así que no hay un
              total.{" "}
              <Link href="/evaluacion/" className="text-accent underline underline-offset-4">
                Ver la evaluación
              </Link>
            </>
          }
        >
          <ul className="grid gap-4 md:grid-cols-3">
            {(["blind", "dev", "demo"] as const).map((id) => (
              <li key={id}>
                <SetCard id={id} result={evaluation[id]} />
              </li>
            ))}
          </ul>
        </Section>

        <Section
          id="capas"
          eyebrow="La pregunta de fondo"
          title={
            <>
              ¿En qué capa <em>se pierde</em>?
            </>
          }
          lead={
            <>
              Una respuesta pasa por cuatro capas. Aquí está cada <VerdictBadge verdict="partial" /> y cada{" "}
              <VerdictBadge verdict="fail" /> en la capa donde se perdió. Del set ciego solo se publican sus cifras.
            </>
          }
        >
          <LayerLoss questions={questions} />
        </Section>
      </Container>
    </PageTransition>
  );
}
