import type { ReactNode } from "react";

import { PlayOnView } from "@/shared/ui/PlayOnView";

/*
 * One small drawing per extraction problem, our own pictograms: glyphs are drawn as paths, never quoted from the
 * documents, and no figure is written. Decorative (the card says it in words). Strokes with `.ill-draw` trace themselves
 * once the card is in view (dashed ones fade in), the right reading after the wrong one; `pathLength={1}` lets one
 * keyframe serve every path.
 */

const ink = {
  fill: "none",
  stroke: "currentColor",
  strokeLinecap: "round",
  strokeLinejoin: "round",
} as const;

/** Lines of text: a column of bars at x, from y, of the given lengths. */
function Lines({
  x,
  y,
  widths,
  gap = 9,
}: {
  x: number;
  y: number;
  widths: number[];
  gap?: number;
}) {
  return (
    <g {...ink} strokeWidth="3" className="text-line-strong">
      {widths.map((w, i) => (
        <path key={i} d={`M${x} ${y + i * gap}h${w}`} />
      ))}
    </g>
  );
}

function Draw({
  d,
  className,
  width = 2,
  dashed = false,
}: {
  d: string;
  className: string;
  width?: number;
  dashed?: boolean;
}) {
  return (
    <path
      {...ink}
      d={d}
      pathLength={1}
      strokeWidth={width}
      className={`${dashed ? "ill-fade" : "ill-draw"} ${className.includes("text-ok") ? "ill-late" : ""} ${className}`}
      strokeDasharray={dashed ? "0.04 0.03" : undefined}
    />
  );
}

/** The degree sign read as a digit: a small ring that grows a tail. */
function OcrNumbers() {
  return (
    <>
      <g {...ink} strokeWidth="3.5" className="text-fg">
        <path d="M22 46h38" />
        <circle cx="70" cy="39" r="5.5" />
        <path d="M128 46h38" />
      </g>
      <Lines x={22} y={70} widths={[58]} />
      <Lines x={128} y={70} widths={[58]} />
      <Draw d="M90 44h22" className="text-accent" />
      <path {...ink} strokeWidth="2" d="M108 39l5 5-5 5" className="text-accent" />
      <circle {...ink} strokeWidth="3.5" cx="176" cy="38" r="6.5" className="text-fail" />
      <Draw d="M182.5 38v13c0 6-4 9-10 9" className="text-fail" width={3.5} />
    </>
  );
}

/** Two columns read side to side: the wrong path zigzags across, the right one goes down each column. */
function Columns() {
  const left = [40, 34, 42, 28, 38];
  const right = [38, 42, 30, 40, 26];
  return (
    <>
      <rect
        {...ink}
        strokeWidth="1.5"
        x="42"
        y="6"
        width="116"
        height="84"
        rx="3"
        className="text-line-strong"
      />
      <Lines x={56} y={20} widths={left} gap={14} />
      <Lines x={108} y={20} widths={right} gap={14} />
      <Draw d="M146 23L60 31M146 37L60 45M146 51L60 59" className="text-fail" dashed />
      <Draw d="M50 16v60" className="text-ok" />
      <Draw d="M102 16v60" className="text-ok" />
      <path
        {...ink}
        strokeWidth="2"
        d="M46 72l4 4 4-4M98 72l4 4 4-4"
        className="ill-late ill-fade text-ok"
      />
    </>
  );
}

/** Two twin tables; the paragraph above that says whom each applies to comes loose from the second one. */
function Tables() {
  const table = (x: number) => (
    <g {...ink} strokeWidth="1.5" className="text-line-strong">
      <rect x={x} y={42} width={72} height={48} rx="2" />
      <path d={`M${x} 54h72M${x} 66h72M${x} 78h72M${x + 24} 42v48M${x + 48} 42v48`} />
    </g>
  );
  return (
    <>
      <Lines x={18} y={10} widths={[64, 46]} />
      <Lines x={110} y={10} widths={[60, 40]} />
      {table(18)}
      {table(110)}
      <Draw d="M54 25v14" className="text-ok" width={2.5} />
      <Draw d="M146 25c0 6 10 8 18 4" className="text-fail" dashed />
      <path {...ink} strokeWidth="2" d="M141 33l8 6m0-6l-8 6" className="text-fail" />
    </>
  );
}

/** A footnote mark glued to a figure inside a cell, then set apart as a superscript. */
function CellNotes() {
  return (
    <>
      <g {...ink} strokeWidth="1.5" className="text-line-strong">
        <rect x="16" y="20" width="76" height="40" rx="2" />
        <rect x="112" y="20" width="76" height="40" rx="2" />
      </g>
      <g {...ink} strokeWidth="3" className="text-fg">
        <path d="M28 40h30" />
        <path d="M124 40h30" />
      </g>
      <path {...ink} strokeWidth="3" d="M62 40h8" className="text-fail" />
      <circle cx="162" cy="31" r="3" className="text-ok" fill="currentColor" />
      <Draw d="M72 74c26 10 60 10 86 -30" className="text-accent" dashed />
    </>
  );
}

/** A term that wraps to a second line; the bad reading files that line under the definition beside it. */
function Definitions() {
  return (
    <>
      <g {...ink} strokeWidth="4" className="text-fg">
        <path d="M18 22h46" />
        <path d="M18 34h30" />
      </g>
      <Lines x={92} y={22} widths={[92, 86, 90, 64]} gap={12} />
      <path
        d="M80 12v70"
        {...ink}
        strokeWidth="1"
        strokeDasharray="3 4"
        className="text-line-strong"
      />
      <Draw d="M50 34c20 0 30 20 52 36" className="text-fail" dashed />
      <Draw d="M14 28v10" className="text-ok" width={3} />
    </>
  );
}

const DRAWINGS: Record<string, () => ReactNode> = {
  "ocr-numbers": OcrNumbers,
  columns: Columns,
  tables: Tables,
  "cell-notes": CellNotes,
  definitions: Definitions,
};

export function ProblemIllustration({ id }: { id: string }) {
  const Drawing = DRAWINGS[id];
  if (!Drawing) return null;
  return (
    <PlayOnView className="border-line bg-sunken/60 grid place-items-center rounded-xl border px-4 py-3">
      <svg aria-hidden="true" viewBox="0 0 200 96" className="h-24 w-auto max-w-full sm:h-28">
        <Drawing />
      </svg>
    </PlayOnView>
  );
}
