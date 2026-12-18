import { CircleCheck, CircleX } from "lucide-react";
import type { Decision, Experiment } from "@/shared/data/schema";
import { DECISION_LABELS, VERDICT_BY_ICON } from "@/shared/lib/labels";
import { Card, cx, formatDate, Section, Tag, VerdictBadge } from "@/shared/ui";

const DECISION_STYLE: Record<Decision, { cls: string; icon: string }> = {
  adopted: { cls: "border-ok/40 bg-ok-soft text-ok", icon: "✓" },
  rejected: { cls: "border-line-strong bg-sunken text-muted", icon: "✕" },
};

/** The log writes the grades with icons; here they are read as words. */
const metricLabel = (metric: string) => metric.replace("✅/⚠️/❌", "aciertos/parciales/fallos");

function Value({ value, after = false }: { value: string; after?: boolean }) {
  const verdict = VERDICT_BY_ICON[value];
  if (verdict) return <VerdictBadge verdict={verdict} />;
  return <span className={cx("font-mono", after ? "font-semibold" : "text-muted")}>{value}</span>;
}

function ExperimentCard({ experiment: e }: { experiment: Experiment }) {
  const { cls, icon } = DECISION_STYLE[e.decision];
  return (
    <Card className="reveal flex h-full flex-col gap-4">
      <div className="flex items-start justify-between gap-3">
        <h3 className="leading-snug font-semibold">{e.name}</h3>
        <span className={cx("inline-flex shrink-0 gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium", cls)}>
          <span aria-hidden="true">{icon}</span>
          {DECISION_LABELS[e.decision]}
        </span>
      </div>
      <p className="text-muted text-sm leading-relaxed">{e.change}</p>
      <div className="border-line bg-sunken rounded-xl border p-4">
        <p className="text-muted text-xs">{metricLabel(e.metric)}</p>
        <p className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-sm">
          <span className="sr-only">Antes: </span>
          <Value value={e.before} />
          <span aria-hidden="true" className="text-accent">
            →
          </span>
          <span className="sr-only">Después: </span>
          <Value value={e.after} after />
        </p>
      </div>
      <p className="text-sm leading-relaxed">
        <strong className="font-semibold">Por qué: </strong>
        {e.cause}.
      </p>
      <p className="text-muted mt-auto flex flex-wrap items-center gap-2 pt-1 text-xs">
        <time dateTime={e.date}>{formatDate(e.date)}</time>
        {e.questions !== "—" && <Tag>{e.questions}</Tag>}
      </p>
    </Card>
  );
}

function Group({ items }: { items: Experiment[] }) {
  return (
    <ul className="grid gap-4 md:grid-cols-2">
      {items.map((e) => (
        <li key={e.id} className="min-w-0">
          <ExperimentCard experiment={e} />
        </li>
      ))}
    </ul>
  );
}

export function Experiments({ experiments }: { experiments: Experiment[] }) {
  const by = (d: Decision) => experiments.filter((e) => e.decision === d);
  const adopted = by("adopted");
  const rejected = by("rejected");
  return (
    <div>
      <Section
        id="adoptados"
        eyebrow={`${adopted.length} adoptados`} icon={CircleCheck}
        title={
          <>
            Lo que <em>se quedó</em>
          </>
        }
        lead="Algunos no subieron el puntaje. Se adoptaron por ser correctos, por privacidad o por quitar ruido."
      >
        <Group items={adopted} />
      </Section>
      <Section
        id="descartados"
        eyebrow={`${rejected.length} descartados`} icon={CircleX}
        title={
          <>
            Lo que <em>no funcionó</em>
          </>
        }
        lead="Varios mejoraban una cifra y empeoraban otra. Quedan apagados y anotados, con su causa."
      >
        <Group items={rejected} />
      </Section>
    </div>
  );
}
