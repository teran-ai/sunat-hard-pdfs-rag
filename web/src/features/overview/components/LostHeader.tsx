import Link from "next/link";
import type { CSSProperties } from "react";

import type { StarRow } from "@/features/hard-pdfs";
import { cx } from "@/shared/ui";
import { PlayOnView } from "@/shared/ui/PlayOnView";

/** A tilted scanned sheet behind the card: a page of the schedule, our own drawing, never the document itself. */
function ScanSheet() {
  const rows = [0, 1, 2, 3, 4];
  const cols = [0, 1, 2, 3, 4, 5];
  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 300 380"
      className="scan-sheet text-line-strong pointer-events-none absolute -top-24 -right-12 -z-10 hidden w-[62%] sm:block"
    >
      <defs>
        <filter id="scan-noise">
          <feTurbulence type="fractalNoise" baseFrequency="1.1" numOctaves="2" seed="7" />
          <feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 0.16 0" />
          <feComposite in2="SourceGraphic" operator="in" />
        </filter>
      </defs>
      <rect width="300" height="380" rx="6" fill="var(--c-raised)" stroke="currentColor" />
      <g stroke="currentColor" strokeWidth="5" strokeLinecap="round" opacity="0.55">
        <path d="M28 40h150" />
        <path d="M28 62h96" opacity="0.6" />
      </g>
      <g fill="none" stroke="currentColor" strokeWidth="1">
        <rect x="28" y="92" width="244" height="168" />
        {rows.map((r) => (
          <path key={r} d={`M28 ${120 + r * 28}h244`} opacity={r === 0 ? 1 : 0.5} />
        ))}
        {cols.slice(1).map((c) => (
          <path key={c} d={`M${28 + c * 40.7} 92v168`} opacity="0.5" />
        ))}
      </g>
      <g stroke="currentColor" strokeWidth="4" strokeLinecap="round" opacity="0.4">
        {rows
          .slice(1)
          .map((r) =>
            cols.map((c) => (
              <path
                key={`${r}-${c}`}
                d={`M${38 + c * 40.7} ${134 + (r - 1) * 28}h${14 + ((r + c) % 3) * 6}`}
              />
            )),
          )}
      </g>
      <g stroke="currentColor" strokeWidth="4" strokeLinecap="round" opacity="0.3">
        <path d="M28 292h232M28 312h200M28 332h220" />
      </g>
      <rect width="300" height="380" rx="6" fill="var(--c-fg)" filter="url(#scan-noise)" />
    </svg>
  );
}

/**
 * The star case in small, told in three beats: the official row, the scan that loses its header, and the cell the
 * system answered next to the one it should have. Pure CSS (`.scan-*` in globals.css); the final frame is the story.
 */
export function LostHeader({ row }: { row: StarRow }) {
  const cells = row.cells.filter((c) => /^\d/.test(c.digit));
  const expected = cells.find((c) => c.expected)!;
  const answered = cells.find((c) => c.answered)!;
  const line = (label: string, ocr: boolean) => (
    <div className={cx("relative", ocr && "scan-zone")}>
      <p className="text-muted text-xs">{label}</p>
      <div className="mt-2 grid grid-cols-6 gap-1 text-center font-mono text-[0.7rem] sm:text-xs">
        {cells.map((c, j) => (
          <span
            key={c.digit}
            style={{ "--j": j } as CSSProperties}
            className={cx(
              "relative rounded-t-md border px-0.5 py-1.5 whitespace-nowrap",
              ocr
                ? "scan-lost border-fail/60 text-fail border-dashed"
                : "border-line-strong bg-sunken",
            )}
          >
            {ocr ? (
              <>
                <span className="scan-qmark">?</span>
                <span className="scan-ghost text-fg absolute inset-0 grid place-items-center">
                  {c.digit.replace(" y ", "·")}
                </span>
              </>
            ) : (
              c.digit.replace(" y ", "·")
            )}
          </span>
        ))}
        {cells.map((c) => (
          <span
            key={c.digit}
            className={cx(
              "border-line rounded-b-md border px-0.5 py-2",
              !ocr && c.expected && "scan-flag scan-flag-late border-ok/50 bg-ok-soft text-ok",
              ocr && c.answered && "scan-flag border-fail/50 bg-fail-soft text-fail",
            )}
          >
            {ocr ? c.ocr.split(" ")[0] : c.original.split(" ")[0]}
          </span>
        ))}
      </div>
      {ocr && <span aria-hidden="true" className="scan-beam" />}
    </div>
  );
  return (
    <PlayOnView className="relative">
      <ScanSheet />
      <figure className="rounded-card border-line bg-surface shadow-lift relative border p-5 sm:p-6">
        <p className="text-sm leading-snug font-medium">{row.question.question}</p>
        <div aria-hidden="true" className="mt-5 grid gap-4">
          {line("PDF oficial: dígito del RUC y día hábil", false)}
          {line("Lo que leyó el OCR", true)}
        </div>
        <figcaption className="border-line text-muted mt-5 border-t pt-4 text-sm leading-relaxed">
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
