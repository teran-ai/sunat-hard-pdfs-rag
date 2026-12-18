import {
  Calculator,
  Database,
  Eraser,
  EyeOff,
  MessageSquareText,
  Presentation,
  Quote,
  ScanText,
  Scissors,
  Search,
  ArrowDownUp,
  Wrench,
  type LucideIcon,
} from "lucide-react";

import type { Layer, QuestionSet } from "@/shared/data/schema";

/** Joins class names; local so this module does not import the ui index, which imports it. */
const cx = (...c: (string | undefined)[]) => c.filter(Boolean).join(" ");

/** The same icon for a layer wherever it shows: the home page, the pipeline, the evaluation. */
export const LAYER_ICONS: Record<Layer, LucideIcon> = {
  extraction: ScanText,
  chunking: Scissors,
  retrieval: Search,
  generation: MessageSquareText,
};

export const SET_ICONS: Record<QuestionSet | "blind", LucideIcon> = {
  blind: EyeOff,
  dev: Wrench,
  demo: Presentation,
};

/** Pipeline steps by title; a step without one shows no icon. */
export const STEP_ICONS: Record<string, LucideIcon> = {
  Extracción: ScanText,
  Limpieza: Eraser,
  Fragmentación: Scissors,
  Índice: Database,
  "Búsqueda por significado": Search,
  Reordenamiento: ArrowDownUp,
  "Cálculo por código": Calculator,
  Respuesta: MessageSquareText,
  "Citas por código": Quote,
};

/** A decorative icon on a soft turquoise tile. Hidden from screen readers: the text next to it says the same. */
export function IconChip({ icon: Icon, className }: { icon: LucideIcon; className?: string }) {
  return (
    <span
      aria-hidden="true"
      className={cx(
        "icon-chip border-accent/25 bg-accent-soft text-accent grid size-10 shrink-0 place-items-center rounded-xl border",
        className,
      )}
    >
      <Icon size={20} strokeWidth={1.75} />
    </span>
  );
}
