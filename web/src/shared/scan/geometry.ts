import type { StaticImageData } from "next/image";

import scanImage from "./scan-cronograma.webp";

/**
 * The one scan the site shows: the synthetic scan of the monthly schedule (#5), cropped to its table by
 * `scripts/export_web_scan.py`. Positions below are in % of that crop, measured on its pixels (column and row rules).
 */
export const SCAN: StaticImageData = scanImage;

/** The synthetic scan is turned a little; overlays turn with it so their boxes sit on the cells. */
export const SCAN_ROTATION_DEG = -0.5;

/** Left edges of the columns, then the right edge of the table: month labels, six digit groups, Buenos Contribuyentes. */
export const SCAN_COLUMNS = [0.62, 10.38, 23.12, 35.75, 48.44, 61.12, 73.75, 86.5, 99.12] as const;

/** The digit header of the RUC: the row the OCR loses. */
export const SCAN_HEADER = { top: 14.45, bottom: 24.48 } as const;

/** Month rows, in the order of the document. */
export const SCAN_MONTHS = [
  "ENERO",
  "FEBRERO",
  "MARZO",
  "ABRIL",
  "MAYO",
  "JUNIO",
  "JULIO",
  "AGOSTO",
  "SEPTIEMBRE",
  "OCTUBRE",
  "NOVIEMBRE",
  "DICIEMBRE",
] as const;
const ROWS_TOP = 24.48;
const ROW_HEIGHT = (96.04 - ROWS_TOP) / SCAN_MONTHS.length;

export type Rect = { left: number; top: number; width: number; height: number };

/** Column `col` (0 = month labels, 1–7 = dates) of month row `row` (0 = ENERO), inset by `pad` %. */
export function cellRect(row: number, col: number, pad = 0.5): Rect {
  const left = SCAN_COLUMNS[col];
  const top = ROWS_TOP + row * ROW_HEIGHT;
  return {
    left: left + pad,
    top: top + pad,
    width: SCAN_COLUMNS[col + 1] - left - 2 * pad,
    height: ROW_HEIGHT - 2 * pad,
  };
}

/** Header cell of date column `col` (1–7). */
export function headerRect(col: number, pad = 0.5): Rect {
  const left = SCAN_COLUMNS[col];
  return {
    left: left + pad,
    top: SCAN_HEADER.top + pad,
    width: SCAN_COLUMNS[col + 1] - left - 2 * pad,
    height: SCAN_HEADER.bottom - SCAN_HEADER.top - 2 * pad,
  };
}

/** Row of a month as the star case names it ("DICIEMBRE"); throws on a name the scan does not have. */
export function monthRow(month: string): number {
  const row = SCAN_MONTHS.indexOf(month.toUpperCase() as (typeof SCAN_MONTHS)[number]);
  if (row < 0) throw new Error(`scan: no row for month ${month}`);
  return row;
}

/** Inline style for a box placed by a Rect. */
export function rectStyle(r: Rect) {
  return { left: `${r.left}%`, top: `${r.top}%`, width: `${r.width}%`, height: `${r.height}%` };
}
