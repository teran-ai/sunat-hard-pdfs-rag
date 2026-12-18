import Image from "next/image";
import Link from "next/link";
import type { CSSProperties } from "react";

import type { StarRow } from "@/features/hard-pdfs";
import { LAYER_LABELS, SET_LABELS } from "@/shared/lib/labels";
import { cx, VerdictBadge } from "@/shared/ui";
import { PlayOnView } from "@/shared/ui/PlayOnView";
import {
  cellRect,
  headerRect,
  monthRow,
  rectStyle,
  SCAN,
  SCAN_MONTHS,
  SCAN_ROTATION_DEG,
  type Rect,
} from "@/shared/scan/geometry";

/** When the beam reaches a box: its top, as a share of the time the beam takes to cross. */
const reach = (r: Rect) =>
  `calc(var(--scan-loop) * var(--scan-cross) * ${(r.top / 100).toFixed(3)})`;

/** The boxes the OCR found on the scan: every date, the digit header lost, and the two cells of the case. */
function OcrLayer({
  row,
  answeredCol,
  expectedCol,
}: {
  row: StarRow;
  answeredCol: number;
  expectedCol: number;
}) {
  const r = monthRow(row.month);
  const lostCols = row.cells.flatMap((c, i) => (/^\d/.test(c.digit) ? [i + 1] : []));
  return (
    <div
      aria-hidden="true"
      className="absolute inset-0"
      style={{ rotate: `${SCAN_ROTATION_DEG}deg` }}
    >
      {lostCols.map((col) => {
        const rect = headerRect(col);
        return (
          <span key={col}>
            <span
              className="scan-box"
              data-state="lost"
              style={{ ...rectStyle(rect), "--d": reach(rect) } as CSSProperties}
            />
            <span
              className="scan-lost"
              style={
                {
                  left: `${rect.left + rect.width / 2}%`,
                  top: `${rect.top}%`,
                  "--d": reach(rect),
                } as CSSProperties
              }
            >
              ?
            </span>
          </span>
        );
      })}
      {SCAN_MONTHS.map((_, month) =>
        row.cells.map((_, i) => {
          const col = i + 1;
          const rect = cellRect(month, col);
          const state =
            month === r && col === answeredCol
              ? "fail"
              : month === r && col === expectedCol
                ? "ok"
                : undefined;
          return (
            <span
              key={`${month}-${col}`}
              className="scan-box"
              data-state={state}
              style={{ ...rectStyle(rect), "--d": reach(rect) } as CSSProperties}
            />
          );
        }),
      )}
    </div>
  );
}

const card = "rounded-card border-line-strong bg-surface shadow-lift border p-4 sm:p-5";

/**
 * The signature of the home page: the synthetic scan of the schedule on a desk, crossed by the scanner's beam. The boxes
 * the OCR finds light up, the digit header is lost, and two cards follow the case to its answer: the chunk that reached
 * the model and the date it gave. Everything comes from the star case; the scan is labelled as a test scan.
 */
export function ScannerStage({ row }: { row: StarRow }) {
  const answeredCol = row.cells.findIndex((c) => c.answered) + 1;
  const expectedCol = row.cells.findIndex((c) => c.expected) + 1;
  const answered = row.cells[answeredCol - 1];
  const expected = row.cells[expectedCol - 1];
  const digits = row.cells.filter((c) => /^\d/.test(c.digit));
  const q = row.question;
  return (
    <PlayOnView watch className="scanner relative grid gap-5 lg:block lg:h-[47rem]">
      <div className="scanner-sheet relative lg:absolute lg:top-36 lg:left-0 lg:w-[118%]">
        <div className="shadow-lift ring-line-strong relative overflow-hidden rounded-sm ring-1">
          <Image
            src={SCAN}
            alt="Escaneado de prueba del cronograma mensual de la SUNAT, con la cabecera de dígitos del RUC marcada como perdida."
            sizes="(min-width: 1024px) 760px, 100vw"
            loading="eager"
            className="block h-auto w-full"
          />
          <OcrLayer row={row} answeredCol={answeredCol} expectedCol={expectedCol} />
          <span aria-hidden="true" className="scan-beam" />
        </div>
      </div>

      <p className="text-muted flex items-center gap-2 font-mono text-[0.7rem] lg:absolute lg:bottom-3 lg:left-0">
        <span aria-hidden="true" className="bg-muted h-px w-6" />
        Escaneado de prueba, hecho desde el PDF oficial
      </p>

      <svg
        aria-hidden="true"
        viewBox="0 0 600 752"
        className="text-scan pointer-events-none absolute inset-0 hidden h-full w-full lg:block"
        fill="none"
      >
        <path
          className="scan-wire"
          d="M150 118 C 190 210, 240 250, 300 300"
          stroke="currentColor"
          strokeWidth="1.5"
        />
        <path
          className="scan-wire"
          d="M540 470 C 580 520, 580 560, 540 590"
          stroke="currentColor"
          strokeWidth="1.5"
        />
      </svg>

      <div className={cx(card, "scan-card lg:absolute lg:top-0 lg:left-0 lg:w-[21rem]")}>
        <p className="text-muted flex justify-between gap-4 font-mono text-[0.68rem] tracking-[0.12em] uppercase">
          <span>Fragmento que llegó al modelo</span>
          <span className="text-ocr">OCR</span>
        </p>
        <p className="mt-3 font-mono text-xs leading-relaxed sm:text-[0.8rem]">
          <span className="text-muted decoration-fail line-through">Último dígito del RUC</span>{" "}
          <span className="bg-fail-soft text-fail rounded px-1">
            {digits.map(() => "?").join(" ")}
          </span>
          <br />
          {row.month} {row.cells.map((c) => c.ocr.split(" ")[0]).join(" ")}
          <br />
          <span className="text-muted">{answered.ocr.replace(/^\S+\s/, "")}</span>
        </p>
      </div>

      <figure
        className={cx(card, "scan-card lg:absolute lg:right-0 lg:bottom-0 lg:w-[23rem]")}
        style={{ "--card-at": "2000ms" } as CSSProperties}
      >
        <div className="flex flex-wrap items-center gap-2 font-mono text-[0.68rem]">
          <span className="text-muted tracking-[0.12em] uppercase">
            {SET_LABELS[q.set]} · Q{q.id}
          </span>
          <VerdictBadge verdict={q.verdict} />
          {q.layer && <span className="text-muted">Capa: {LAYER_LABELS[q.layer]}</span>}
        </div>
        <p className="mt-3 text-sm leading-snug font-medium">{q.question}</p>
        <div className="mt-4 grid grid-cols-2 gap-2.5">
          <div className="border-fail/40 bg-fail-soft rounded-xl border px-3 py-2.5">
            <p className="text-muted text-xs">✕ Respondió</p>
            <p className="figure text-fail mt-1 text-2xl">día {parseInt(answered.ocr)}</p>
          </div>
          <div className="border-ok/40 bg-ok-soft rounded-xl border px-3 py-2.5">
            <p className="text-muted text-xs">✓ PDF oficial</p>
            <p className="figure text-ok mt-1 text-2xl">día {parseInt(expected.original)}</p>
          </div>
        </div>
        <figcaption className="text-muted mt-4 text-xs leading-relaxed sm:text-sm">
          Al leer el escaneado de prueba se perdió la cabecera. El sistema respondió el día{" "}
          {parseInt(answered.ocr)}; era el {parseInt(expected.original)}.{" "}
          <Link href="/pdf-dificiles/" className="text-accent underline underline-offset-4">
            Ver el caso
          </Link>
        </figcaption>
      </figure>
    </PlayOnView>
  );
}
