import { ScanSearch } from "lucide-react";
import Link from "next/link";
import type { CSSProperties } from "react";

import type { CorpusDoc, StarCase as StarCaseData } from "@/shared/data/schema";
import { LAYER_LABELS, SET_LABELS } from "@/shared/lib/labels";
import { Card, cx, ExternalLink, Section, Tag, VerdictBadge } from "@/shared/ui";
import { PlayOnView } from "@/shared/ui/PlayOnView";
import { AnswerText } from "@/shared/ui/RichText";

import { monthRow } from "@/shared/scan/geometry";

import type { OcrSchedule, ScheduleCell, StarRow } from "../model";
import { ScanXRay, type XRayMark } from "./ScanXRay";

/**
 * The month's row turned on its side (one date per line), so it fits a phone: the PDF on the left, the OCR on the right.
 * In view, the OCR column is read row by row, then the answered date and the right one light up (`.scan-*`).
 */
function ScheduleTable({ month, cells }: { month: string; cells: ScheduleCell[] }) {
  return (
    <PlayOnView>
      <table
        className="w-full border-collapse text-left text-xs sm:text-sm"
        style={{ "--scan-start": "0ms" } as CSSProperties}
      >
        <caption className="text-muted pb-3 text-left text-sm">
          Fila de <strong className="text-fg font-semibold">{month}</strong>, una fecha por línea
        </caption>
        <thead>
          <tr className="align-bottom">
            <th scope="col" className="border-line-strong w-[24%] border-b py-2 pr-2 font-medium">
              Último dígito del RUC
            </th>
            <th scope="col" className="border-line-strong border-b px-2 py-2 font-medium">
              En el PDF oficial
            </th>
            <th
              scope="col"
              className="border-line-strong bg-sunken border-b border-l px-2 py-2 font-medium"
            >
              Lo que leyó el OCR
              <span className="text-fail block font-normal">sin el dígito</span>
            </th>
          </tr>
        </thead>
        <tbody>
          {cells.map((c, j) => (
            <tr
              key={c.digit}
              className={cx("align-top", c.expected && "scan-flag scan-flag-late bg-ok-soft")}
            >
              <th scope="row" className="border-line border-b py-2 pr-2 pl-1 font-mono font-medium">
                {c.digit}
              </th>
              <td className="border-line border-b px-2 py-2">
                {c.original}
                {c.expected && (
                  <span className="scan-flag-late scan-appear text-ok mt-0.5 block font-medium">
                    ✓ La que corresponde
                  </span>
                )}
              </td>
              <td
                style={{ "--j": j } as CSSProperties}
                className={cx(
                  "scan-pass border-line border-b border-l px-2 py-2 font-mono",
                  c.answered ? "scan-flag bg-fail-soft" : "bg-sunken",
                )}
              >
                {c.ocr}
                {c.answered && (
                  <span className="scan-appear text-fail mt-0.5 block font-sans font-medium">
                    ✕ La que respondió
                  </span>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </PlayOnView>
  );
}

function StarQuestion({ row }: { row: StarRow }) {
  const { question: q } = row;
  return (
    <li className="min-w-0">
      <Card className="flex h-full flex-col gap-6">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <Tag>
              {SET_LABELS[q.set]} · Q{q.id}
            </Tag>
            <VerdictBadge verdict={q.verdict} />
            {q.layer && <Tag>Capa: {LAYER_LABELS[q.layer]}</Tag>}
          </div>
          <h3 className="mt-4 text-lg leading-snug font-semibold text-balance">{q.question}</h3>
        </div>

        <ScheduleTable month={row.month} cells={row.cells} />

        <div className="mt-auto grid gap-4">
          <div>
            <h4 className="eyebrow">Respuesta del sistema</h4>
            <blockquote className="border-line-strong mt-2 border-l-2 pl-4 text-sm">
              <AnswerText text={q.answer} />
            </blockquote>
          </div>
          {q.note && (
            <div>
              <h4 className="eyebrow">Qué falló</h4>
              <p className="text-muted mt-2 text-sm leading-relaxed">{q.note}</p>
            </div>
          )}
          <Link
            href={`/preguntas/${q.key}/`}
            className="text-accent justify-self-start text-sm underline underline-offset-4"
          >
            Ver la pregunta completa
          </Link>
        </div>
      </Card>
    </li>
  );
}

/** The cells of the case on the scan: the date each question should get, and the one the system gave, if any. */
function xrayMarks(rows: StarRow[]): XRayMark[] {
  return rows.flatMap((row) =>
    row.cells.flatMap((c, i): XRayMark[] => {
      const at = { row: monthRow(row.month), col: i + 1 };
      return [
        ...(c.expected ? [{ ...at, kind: "ok" as const }] : []),
        ...(c.answered ? [{ ...at, kind: "fail" as const }] : []),
      ];
    }),
  );
}

export function StarCase({
  star,
  rows,
  doc,
  ocr,
}: {
  star: StarCaseData;
  rows: StarRow[];
  doc: CorpusDoc;
  ocr: OcrSchedule;
}) {
  const lostCols = rows[0].cells.flatMap((c, i) => (/^\d/.test(c.digit) ? [i + 1] : []));
  return (
    <Section
      id="caso-estrella"
      eyebrow="Caso estrella · sin resolver"
      icon={ScanSearch}
      title={star.title}
      lead={
        <>
          {star.problem} Aun así conserva el {star.number_recall} de los números del documento: el
          porcentaje no avisa del problema.
        </>
      }
    >
      <div className="mb-8">
        <ScanXRay rows={ocr.rows} lostCols={lostCols} header={ocr.header} marks={xrayMarks(rows)} />
      </div>
      <ul className="grid gap-5 lg:grid-cols-2">
        {rows.map((row) => (
          <StarQuestion key={row.key} row={row} />
        ))}
      </ul>
      <p className="measure text-muted mt-5 text-sm leading-relaxed">
        La primera respuesta reconoce que no tiene la fecha. La segunda es peor: da un día
        equivocado, con su cita, y parece correcta.
      </p>
      <p className="measure text-muted mt-3 text-sm leading-relaxed">
        El escaneado es de prueba: se hizo desde el PDF oficial, con ruido, desenfoque y rotación,
        para poder medir cuánto pierde el OCR. El original:{" "}
        <ExternalLink href={doc.url}>{doc.title}</ExternalLink>.
      </p>
    </Section>
  );
}
