import Image from "next/image";
import Link from "next/link";
import type { CSSProperties } from "react";

import type { StarRow } from "@/features/hard-pdfs";
import { cx } from "@/shared/ui";
import { PlayOnView } from "@/shared/ui/PlayOnView";

import scan from "../assets/scan-cronograma.webp";

/**
 * The synthetic scan of the schedule (#5), tilted behind the card, with the header row that the OCR loses marked. The one
 * image of a scan on the site: `scripts/export_web_scan.py` writes it from data/scanned/.
 */
function ScanPhoto() {
  return (
    <div className="scan-photo relative">
      <Image
        src={scan}
        alt=""
        sizes="(min-width: 1024px) 560px, 100vw"
        loading="eager"
        className="border-line-strong shadow-lift block h-auto w-full rounded-md border"
      />
      {/* The digit header of the table: left/top/size in % of the crop. */}
      <span
        aria-hidden="true"
        className="scan-mark border-accent bg-accent/10 absolute top-[14.6%] left-[9.6%] h-[9.4%] w-[77%] rounded-sm border-2"
      />
      <span className="bg-bg/90 text-muted absolute top-2 right-2 rounded-full px-2.5 py-1 font-mono text-[0.65rem] tracking-wide uppercase">
        Escaneado de prueba
      </span>
    </div>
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
      <ScanPhoto />
      <figure className="rounded-card border-line bg-surface shadow-lift relative -mt-[18%] ml-3 border p-5 sm:ml-10 sm:p-6">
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
