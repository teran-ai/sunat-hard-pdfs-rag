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

const SIZES = {
  sm: { box: "size-9", icon: 16 },
  md: { box: "size-11", icon: 20 },
  lg: { box: "size-12", icon: 22 },
} as const;

/**
 * The site's icon: a glowing turquoise ring (globals.css .icon-ring), the same as the pipeline nodes. Decorative and
 * hidden from screen readers: the words next to it say the same.
 */
export function IconChip({
  icon: Icon,
  size = "md",
  className,
}: {
  icon: LucideIcon;
  size?: keyof typeof SIZES;
  className?: string;
}) {
  const s = SIZES[size];
  return (
    <span
      aria-hidden="true"
      className={cx("icon-ring grid shrink-0 place-items-center", s.box, className)}
    >
      <Icon size={s.icon} strokeWidth={1.75} />
    </span>
  );
}
