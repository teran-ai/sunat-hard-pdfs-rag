import type { CSSProperties, ReactNode } from "react";

import type { Verdict } from "@/shared/data/schema";
import { VERDICT_LABELS } from "@/shared/lib/labels";

function cx(...classes: (string | false | null | undefined)[]) {
  return classes.filter(Boolean).join(" ");
}

export function Container({ children, className }: { children: ReactNode; className?: string }) {
  return <div className={cx("mx-auto w-full max-w-6xl px-5 sm:px-8", className)}>{children}</div>;
}

export function PageHeader({ title, lead, eyebrow }: { title: ReactNode; lead?: ReactNode; eyebrow?: string }) {
  return (
    <header className="mb-10 border-b border-line pb-10">
      {eyebrow && (
        <p className="eyebrow rise mb-4 flex items-center gap-2">
          <span aria-hidden="true" className="h-px w-6 bg-accent" />
          {eyebrow}
        </p>
      )}
      <h1 className="display rise text-4xl text-balance sm:text-5xl lg:text-6xl" style={{ "--i": 1 } as CSSProperties}>
        {title}
      </h1>
      {lead && (
        <p className="measure rise mt-5 text-lg leading-relaxed text-muted" style={{ "--i": 2 } as CSSProperties}>
          {lead}
        </p>
      )}
    </header>
  );
}

const TALLY_PARTS = [
  { key: "ok", label: "aciertos", one: "acierto", cls: "bg-ok-fill", text: "text-ok" },
  { key: "partial", label: "parciales", one: "parcial", cls: "bg-partial-fill", text: "text-partial" },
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
      <div aria-hidden="true" className={cx("flex gap-0.5 overflow-hidden rounded-full bg-sunken", emphasis ? "h-4" : "h-3")}>
        {TALLY_PARTS.map((p) =>
          tally[p.key] ? (
            <span
              key={p.key}
              className={cx(p.cls, "bar-grow h-full first:rounded-l-full last:rounded-r-full")}
              style={{ width: `${(tally[p.key] / tally.questions) * 100}%` }}
            />
          ) : null,
        )}
      </div>
      <p className="font-mono text-xs text-muted sm:text-right sm:whitespace-nowrap">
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
  children,
}: {
  /** May hold an <em> for the italic accent of the display face. */
  title: ReactNode;
  id?: string;
  /** Small mono kicker above the title, e.g. "01 · El problema". */
  eyebrow?: string;
  lead?: ReactNode;
  children: ReactNode;
}) {
  const headingId = id ? `${id}-titulo` : undefined;
  return (
    <section id={id} aria-labelledby={headingId} className="mt-20 first:mt-0 sm:mt-28">
      <div className="reveal mb-8">
        {eyebrow && <p className="eyebrow mb-3">{eyebrow}</p>}
        <h2 id={headingId} className="display text-3xl text-balance sm:text-4xl">
          {title}
        </h2>
        {lead && <p className="measure mt-4 text-muted">{lead}</p>}
      </div>
      {children}
    </section>
  );
}

export function Card({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <div className={cx("rounded-card border border-line bg-surface p-5 shadow-card sm:p-6", className)}>
      {children}
    </div>
  );
}

/** The fixed notice under the header of every page. Short, so it fits a phone without eating the screen. */
export function PregeneratedNotice() {
  return (
    <aside aria-label="Aviso" className="border-t border-accent/25 bg-accent-soft text-xs leading-snug">
      <Container className="flex items-baseline gap-2 py-1.5">
        <span aria-hidden="true" className="size-1.5 shrink-0 -translate-y-px rounded-full bg-accent" />
        <p>
          <strong className="font-semibold">Respuestas pregeneradas</strong> con el sistema corriendo en local. Aquí no
          se pueden hacer preguntas propias.
        </p>
      </Container>
    </aside>
  );
}

const VERDICT_STYLE: Record<Verdict, { cls: string; icon: string }> = {
  ok: { cls: "bg-ok-soft text-ok border-ok/40", icon: "✓" },
  partial: { cls: "bg-partial-soft text-partial border-partial/40", icon: "◐" },
  fail: { cls: "bg-fail-soft text-fail border-fail/40", icon: "✕" },
};

/** Manual grade: icon + word, never color alone. */
export function VerdictBadge({ verdict }: { verdict: Verdict }) {
  const { cls, icon } = VERDICT_STYLE[verdict];
  return (
    <span
      className={cx(
        "inline-flex shrink-0 items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium",
        cls,
      )}
    >
      <span aria-hidden="true" className="grid size-3.5 place-items-center rounded-full bg-current/15 text-[0.6rem] leading-none">
        {icon}
      </span>
      {VERDICT_LABELS[verdict]}
    </span>
  );
}

export function Tag({ children, tone = "neutral" }: { children: ReactNode; tone?: "neutral" | "accent" }) {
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
    <div className="rounded-card border border-line bg-surface p-5 shadow-card">
      <dt className="text-sm text-muted">{label}</dt>
      <dd className="figure mt-2 text-4xl">{value}</dd>
      {hint && <dd className="mt-2 text-xs text-muted">{hint}</dd>}
    </div>
  );
}

/** Chevron of selects and disclosure rows. */
export function Chevron({ className }: { className?: string }) {
  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 12 8"
      className={cx("w-3 shrink-0 text-muted", className)}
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
      className="text-accent underline decoration-accent/40 underline-offset-4 transition-colors hover:decoration-accent"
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
