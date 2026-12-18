"use client";

import Image from "next/image";
import {
  useEffect,
  useRef,
  useState,
  type CSSProperties,
  type KeyboardEvent,
  type PointerEvent,
} from "react";

import { cx } from "@/shared/ui";
import {
  cellRect,
  headerRect,
  rectStyle,
  SCAN,
  SCAN_MONTHS,
  SCAN_ROTATION_DEG,
} from "@/shared/scan/geometry";

export type XRayMark = { row: number; col: number; kind: "ok" | "fail" };

const VIEWS = [
  { label: "PDF", x: 100 },
  { label: "Comparar", x: 50 },
  { label: "OCR", x: 0 },
] as const;

/**
 * The scan of the schedule and, from the handle to the right, what the OCR read in its place: the dates as they were
 * indexed, the digit header empty. Drag the handle, use the arrow keys on it, or pick a view. On first sight the handle
 * slides in from the right once, unless the visitor prefers reduced motion.
 */
export function ScanXRay({
  rows,
  lostCols,
  header,
  marks,
}: {
  rows: string[][];
  /** Header columns (1–7) the OCR lost. */
  lostCols: number[];
  /** What survived of the header, without a column. */
  header: string[];
  marks: XRayMark[];
}) {
  const [x, setX] = useState(50);
  const view = useRef<HTMLDivElement>(null);
  const dragging = useRef(false);

  useEffect(() => {
    const el = view.current;
    if (!el || !el.offsetWidth || typeof IntersectionObserver === "undefined") return;
    if (typeof matchMedia === "function" && matchMedia("(prefers-reduced-motion: reduce)").matches)
      return;
    // On a phone the viewer scrolls sideways: start and end the slide inside the part that is on screen.
    const seen =
      Math.min(1, (el.parentElement?.clientWidth ?? el.offsetWidth) / el.offsetWidth) * 100;
    const from = seen * 0.92;
    const to = Math.min(50, seen / 2);
    setX(from);
    const io = new IntersectionObserver(
      ([e]) => {
        if (!e.isIntersecting) return;
        io.disconnect();
        const start = performance.now();
        const step = (t: number) => {
          const k = Math.min(1, (t - start) / 1400);
          setX(from - (from - to) * (1 - (1 - k) ** 3));
          if (k < 1 && !dragging.current) requestAnimationFrame(step);
        };
        requestAnimationFrame(step);
      },
      { threshold: 0.2 }, // low: on a phone most of the viewer is off to the side
    );
    io.observe(el);
    return () => io.disconnect();
  }, []);

  const moveTo = (e: PointerEvent<HTMLDivElement>) => {
    const r = e.currentTarget.getBoundingClientRect();
    setX(Math.min(100, Math.max(0, ((e.clientX - r.left) / r.width) * 100)));
  };
  const onKey = (e: KeyboardEvent<HTMLDivElement>) => {
    const step = e.shiftKey ? 20 : 5;
    const next = { ArrowLeft: x - step, ArrowRight: x + step, Home: 0, End: 100 }[e.key];
    if (next === undefined) return;
    e.preventDefault();
    setX(Math.min(100, Math.max(0, next)));
  };
  const markAt = (row: number, col: number) =>
    marks.find((m) => m.row === row && m.col === col)?.kind;

  return (
    <figure className="rounded-card border-line-strong bg-surface shadow-lift overflow-hidden border">
      <div className="border-line text-muted flex flex-wrap items-center gap-3 border-b px-4 py-3 font-mono text-xs">
        <span className="border-line bg-sunken rounded-lg border px-3 py-1">
          R.S. 281-2022/SUNAT · Anexo I · escaneado de prueba
        </span>
        <span>p. 1</span>
        <div
          role="group"
          aria-label="Vista"
          className="border-line bg-sunken ml-auto flex rounded-full border p-0.5"
        >
          {VIEWS.map((v) => (
            <button
              key={v.label}
              type="button"
              aria-pressed={x === v.x}
              onClick={() => setX(v.x)}
              className={cx(
                "rounded-full px-3 py-1 transition-colors",
                x === v.x ? "bg-raised text-fg" : "hover:text-fg",
              )}
            >
              {v.label}
            </button>
          ))}
        </div>
      </div>

      <div className="overflow-x-auto">
        <div
          ref={view}
          className="xray xray-view relative min-w-[46rem] cursor-ew-resize touch-pan-y select-none"
          style={{ "--x": `${x}%` } as CSSProperties}
          onPointerDown={(e) => {
            dragging.current = true;
            e.currentTarget.setPointerCapture(e.pointerId);
            moveTo(e);
          }}
          onPointerMove={(e) => dragging.current && moveTo(e)}
          onPointerUp={() => (dragging.current = false)}
          onPointerCancel={() => (dragging.current = false)}
        >
          <Image
            src={SCAN}
            alt="Escaneado de prueba del cronograma mensual de la SUNAT (R.S. 281-2022/SUNAT, Anexo I)."
            sizes="(min-width: 1280px) 1160px, 100vw"
            className="block h-auto w-full"
            draggable={false}
          />

          <div className="xray-machine absolute inset-0" aria-label="Lo que leyó el OCR" role="img">
            <div className="absolute inset-0" style={{ rotate: `${SCAN_ROTATION_DEG}deg` }}>
              {lostCols.map((col) => (
                <span
                  key={col}
                  className="border-fail text-fail absolute grid place-items-center rounded-sm border-[1.5px] border-dashed font-mono text-sm"
                  style={rectStyle(headerRect(col))}
                >
                  ?
                </span>
              ))}
              {SCAN_MONTHS.map((month, r) => (
                <span key={month}>
                  <span
                    className="xray-cell text-muted border-line-strong absolute flex items-center rounded-sm border px-1"
                    style={rectStyle(cellRect(r, 0))}
                  >
                    {month}
                  </span>
                  {rows[r].map((text, i) => {
                    const kind = markAt(r, i + 1);
                    return (
                      <span
                        key={i}
                        className={cx(
                          "xray-cell absolute overflow-hidden rounded-sm border px-1 py-0.5",
                          kind === "fail" && "border-fail bg-fail-soft text-fail",
                          kind === "ok" && "border-ok bg-ok-soft text-ok",
                          !kind && "border-ocr/50 bg-ocr-soft text-ocr",
                        )}
                        style={rectStyle(cellRect(r, i + 1))}
                      >
                        {kind === "fail" && "✕ "}
                        {kind === "ok" && "✓ "}
                        {text}
                      </span>
                    );
                  })}
                </span>
              ))}
            </div>
            <p className="bg-surface/90 border-line text-ocr absolute top-2 right-3 rounded-full border px-3 py-1 font-mono text-[0.7rem]">
              Lo que leyó el OCR
            </p>
          </div>

          <p className="bg-surface/90 border-line text-fg absolute top-2 left-3 rounded-full border px-3 py-1 font-mono text-[0.7rem]">
            Escaneado de prueba
          </p>

          <div
            role="slider"
            tabIndex={0}
            aria-label="Comparar el escaneado con lo que leyó el OCR"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={Math.round(x)}
            aria-valuetext={`${Math.round(100 - x)} % de la tabla como la leyó el OCR`}
            onKeyDown={onKey}
            className="bg-scan absolute inset-y-0 w-0.5 -translate-x-px"
            style={{ left: `${x}%` }}
          >
            <span className="bg-scan text-scan-fg shadow-lift absolute top-1/2 left-1/2 grid size-11 -translate-1/2 place-items-center rounded-full text-lg font-bold">
              ⇆
            </span>
          </div>
        </div>
      </div>

      <figcaption className="border-line text-muted border-t px-4 py-3 text-sm leading-relaxed">
        El OCR leyó las {rows.flat().length} fechas en orden, con sus errores de lectura. De la
        cabecera solo quedó «{header.join(" ")}», sin decir de qué columna era.
      </figcaption>
    </figure>
  );
}
