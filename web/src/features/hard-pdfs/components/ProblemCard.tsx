import type { ReactNode } from "react";

import type { CorpusDoc, Problem } from "@/shared/data/schema";
import { VERDICT_BY_ICON } from "@/shared/lib/labels";
import { Card, cx, ExternalLink, VerdictBadge } from "@/shared/ui";

import { ProblemIllustration } from "./ProblemIllustration";

function Figure({
  label,
  value,
  after = false,
}: {
  label: string;
  value: string;
  after?: boolean;
}) {
  const verdict = VERDICT_BY_ICON[value];
  return (
    <div className="min-w-0">
      <dt className="text-muted text-xs">{label}</dt>
      <dd
        className={cx(
          "mt-1.5",
          !verdict && "figure text-3xl sm:text-4xl",
          !verdict && !after && "text-muted",
        )}
      >
        {verdict ? <VerdictBadge verdict={verdict} /> : value}
      </dd>
    </div>
  );
}

function Row({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div>
      <dt className="eyebrow">{label}</dt>
      <dd className="mt-1.5 text-sm leading-relaxed">{children}</dd>
    </div>
  );
}

/** One extraction problem: what went wrong, the fix, its figure before and after, and what the figure does not say. */
export function ProblemCard({
  problem: p,
  docs,
  num,
}: {
  problem: Problem;
  docs: CorpusDoc[];
  num: number;
}) {
  return (
    <Card className="reveal flex h-full flex-col gap-6">
      <h3 className="display flex gap-3 text-2xl text-balance">
        <span
          aria-hidden="true"
          className="text-bronze font-mono text-sm leading-8 font-medium tracking-normal"
        >
          {String(num).padStart(2, "0")}
        </span>
        {p.title}
      </h3>

      <ProblemIllustration id={p.id} />

      <div className="border-line bg-sunken rounded-xl border p-4">
        <p className="text-muted text-xs leading-relaxed">{p.metric}</p>
        <dl className="mt-3 grid grid-cols-[auto_auto_1fr] items-end gap-x-4">
          <Figure label="Antes" value={p.before} />
          <div aria-hidden="true" className="text-accent pb-1 text-xl">
            →
          </div>
          <Figure label="Después" value={p.after} after />
        </dl>
      </div>

      <dl className="grid gap-4">
        <Row label="Problema">{p.problem}</Row>
        <Row label="Arreglo">{p.fix}</Row>
        {p.validation && <Row label="Comprobación">{p.validation}</Row>}
      </dl>

      {docs.length > 0 && (
        <ul className="border-line text-muted mt-auto grid gap-1 border-t pt-4 text-xs leading-relaxed">
          {docs.map((d) => (
            <li key={d.num}>
              #{d.num}: <ExternalLink href={d.url}>{d.title}</ExternalLink>
              {d.scanned && " · escaneado de prueba, hecho desde este original"}
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}
