import type { LucideIcon } from "lucide-react";
import type { CSSProperties, ReactNode } from "react";

import type { Verdict } from "@/shared/data/schema";
import { VERDICT_LABELS } from "@/shared/lib/labels";

import { IconChip } from "./icons";

function cx(...classes: (string | false | null | undefined)[]) {
  return classes.filter(Boolean).join(" ");
}

export function Container({ children, className }: { children: ReactNode; className?: string }) {
  return <div className={cx("mx-auto w-full max-w-6xl px-5 sm:px-8", className)}>{children}</div>;
}

export function PageHeader({
  title,
  lead,
  eyebrow,
  icon,
}: {
  title: ReactNode;
  lead?: ReactNode;
  eyebrow?: string;
  /** The page's own icon, on a tile next to the eyebrow. Decorative. */
  icon?: LucideIcon;
}) {
  return (
    <header className="border-line mb-10 border-b pb-10">
      {eyebrow && (
        <div className="rise mb-5 flex items-center gap-3">
          {icon && <IconChip icon={icon} size="lg" />}
          <p className="eyebrow flex items-center gap-2">
            {!icon && <span aria-hidden="true" className="bg-accent h-px w-6" />}
            {eyebrow}
          </p>
        </div>
      )}
      <h1
        className="display rise text-4xl text-balance sm:text-5xl lg:text-6xl"
        style={{ "--i": 1 } as CSSProperties}
      >
        {title}
      </h1>
      {lead && (
        <p
          className="measure rise text-muted mt-5 text-lg leading-relaxed"
          style={{ "--i": 2 } as CSSProperties}
        >
          {lead}
        </p>
      )}
    </header>
  );
}

const TALLY_PARTS = [
  { key: "ok", label: "aciertos", one: "acierto", cls: "bg-ok-fill", text: "text-ok" },
  {
    key: "partial",
    label: "parciales",
    one: "parcial",
    cls: "bg-partial-fill",
    text: "text-partial",
  },
  { key: "fail", label: "fallos", one: "fallo", cls: "bg-fail-fill", text: "text-fail" },
] as const;

/**
 * Manual grades as one stacked bar. The bar is decorative; the same numbers are always written next to it, so color
 * is never the only carrier of the information.
 */
export function VerdictBar({
  label,
  tally,
  emphasis = false,
}: {
  label: ReactNode;
  tally: { questions: number; ok: number; partial: number; fail: number };
  emphasis?: boolean;
}) {
  return (
    <div className="grid gap-2 sm:grid-cols-[13rem_minmax(6rem,1fr)_auto] sm:items-center sm:gap-5">
      <p className={cx("text-sm", emphasis ? "font-semibold" : "text-muted")}>{label}</p>
      <div
        aria-hidden="true"
        className={cx("flex gap-1 overflow-hidden rounded-full", emphasis ? "h-4" : "h-3")}
      >
        {TALLY_PARTS.map((p) =>
          tally[p.key] ? (
            <span
              key={p.key}
              className={cx(p.cls, "bar-grow h-full rounded-full")}
              style={{ width: `${(tally[p.key] / tally.questions) * 100}%` }}
            />
          ) : null,
        )}
      </div>
      <p className="text-muted font-mono text-xs sm:text-right sm:whitespace-nowrap">
        {TALLY_PARTS.map((p, i) => (
          <span key={p.key}>
            {i > 0 && " · "}
            <span className={p.text}>{tally[p.key]}</span> {tally[p.key] === 1 ? p.one : p.label}
          </span>
        ))}{" "}
        <span className="text-muted">/ {tally.questions}</span>
      </p>
    </div>
  );
}

export function Section({
  title,
  id,
  eyebrow,
  lead,
  icon,
  children,
}: {
  /** May hold an <em> for the italic accent of the display face. */
  title: ReactNode;
  id?: string;
  /** Small mono kicker above the title, e.g. "01 · El problema". */
  eyebrow?: string;
  lead?: ReactNode;
  /** The section's icon, in a ring next to the eyebrow. Decorative. */
  icon?: LucideIcon;
  children: ReactNode;
}) {
  const headingId = id ? `${id}-titulo` : undefined;
  return (
    <section id={id} aria-labelledby={headingId} className="mt-20 first:mt-0 sm:mt-28">
      <div className="reveal mb-8">
        {eyebrow && (
          <div className="mb-4 flex items-center gap-3">
            {icon && <IconChip icon={icon} size="sm" />}
            <p className="eyebrow">{eyebrow}</p>
          </div>
        )}
        <h2 id={headingId} className="display text-3xl text-balance sm:text-4xl">
          {title}
        </h2>
        {lead && <p className="measure text-muted mt-4">{lead}</p>}
      </div>
      {children}
    </section>
  );
}

export function Card({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <div
      className={cx("rounded-card border-line bg-surface shadow-card border p-5 sm:p-6", className)}
    >
      {children}
    </div>
  );
}

/** The fixed notice under the header of every page. Short, so it fits a phone without eating the screen. */
export function PregeneratedNotice() {
  return (
    <aside
      aria-label="Aviso"
      className="border-accent/25 bg-accent-soft border-t text-xs leading-snug"
    >
      <Container className="flex items-baseline gap-2 py-1.5">
        <span
          aria-hidden="true"
          className="bg-accent size-1.5 shrink-0 -translate-y-px rounded-full"
        />
        <p>
          <strong className="font-semibold">Respuestas pregeneradas</strong> con el sistema
          corriendo en local. Aquí no se pueden hacer preguntas propias.
        </p>
      </Container>
    </aside>
  );
}

const VERDICT_STYLE: Record<Verdict, { cls: string; dot: string; icon: string }> = {
  ok: { cls: "bg-ok-soft text-ok border-ok/55", dot: "bg-ok-fill", icon: "✓" },
  partial: {
    cls: "bg-partial-soft text-partial border-partial/55",
    dot: "bg-partial-fill",
    icon: "◐",
  },
  fail: { cls: "bg-fail-soft text-fail border-fail/55", dot: "bg-fail-fill", icon: "✕" },
};

/** Manual grade: a solid disc with its icon, then the word; never color alone. */
export function VerdictBadge({ verdict }: { verdict: Verdict }) {
  const { cls, dot, icon } = VERDICT_STYLE[verdict];
  return (
    <span
      className={cx(
        "inline-flex shrink-0 items-center gap-1.5 rounded-full border py-0.5 pr-2.5 pl-1 text-xs font-semibold",
        cls,
      )}
    >
      <span
        aria-hidden="true"
        className={cx(
          "verdict-dot text-surface grid size-4 place-items-center rounded-full text-[0.62rem] leading-none font-bold",
          dot,
        )}
      >
        {icon}
      </span>
      {VERDICT_LABELS[verdict]}
    </span>
  );
}

export function Tag({
  children,
  tone = "neutral",
}: {
  children: ReactNode;
  tone?: "neutral" | "accent";
}) {
  return (
    <span
      className={cx(
        "inline-flex items-center rounded-md border px-2 py-0.5 font-mono text-xs",
        tone === "accent"
          ? "border-accent/40 bg-accent-soft text-accent"
          : "border-line bg-sunken text-muted",
      )}
    >
      {children}
    </span>
  );
}

export function Stat({ value, label, hint }: { value: ReactNode; label: string; hint?: string }) {
  return (
    <div className="rounded-card border-line bg-surface shadow-card border p-5">
      <dt className="text-muted text-sm">{label}</dt>
      <dd className="figure mt-2 text-4xl">{value}</dd>
      {hint && <dd className="text-muted mt-2 text-xs">{hint}</dd>}
    </div>
  );
}

/** Chevron of selects and disclosure rows. */
export function Chevron({ className }: { className?: string }) {
  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 12 8"
      className={cx("text-muted w-3 shrink-0", className)}
      fill="none"
      stroke="currentColor"
      strokeWidth="1.6"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="M1 1.5l5 5 5-5" />
    </svg>
  );
}

export function ExternalLink({ href, children }: { href: string; children: ReactNode }) {
  return (
    <a
      href={href}
      target="_blank"
      rel="noopener noreferrer"
      className="text-accent decoration-accent/40 hover:decoration-accent underline underline-offset-4 transition-colors"
    >
      {children}
      <span className="sr-only"> (se abre en una pestaña nueva)</span>
    </a>
  );
}

export function formatDate(iso: string): string {
  const [y, m, d] = iso.split("-").map(Number);
  return new Date(Date.UTC(y, m - 1, d)).toLocaleDateString("es-PE", {
    day: "numeric",
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  });
}

export { cx };
