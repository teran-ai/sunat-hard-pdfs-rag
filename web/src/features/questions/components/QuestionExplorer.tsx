"use client";

import Link from "next/link";
import { useId, useMemo, useState } from "react";

import { LAYERS, QUESTION_TYPES, SETS, VERDICTS } from "@/shared/data/enums";
import type { Verdict } from "@/shared/data/schema";
import { LAYER_LABELS, SET_LABELS, TYPE_LABELS, VERDICT_LABELS } from "@/shared/lib/labels";
import { Chevron, Tag, VerdictBadge, cx } from "@/shared/ui";

import { EMPTY_FILTERS, filterQuestions, type Filters, type QuestionSummary } from "../model";

const VERDICT_TONE: Record<Verdict, string> = {
  ok: "bg-ok-fill",
  partial: "bg-partial-fill",
  fail: "bg-fail-fill",
};

function Select<T extends string>({
  label,
  all,
  value,
  options,
  labels,
  onChange,
}: {
  label: string;
  all: string;
  value: T | "";
  options: readonly T[];
  labels: Record<T, string>;
  onChange: (value: T | "") => void;
}) {
  const id = useId();
  return (
    <div>
      <label htmlFor={id} className="text-muted mb-1.5 block text-xs">
        {label}
      </label>
      <div className="relative">
        <Chevron className="pointer-events-none absolute top-1/2 right-3.5 -translate-y-1/2" />
        <select
          id={id}
          value={value}
          onChange={(e) => onChange(e.target.value as T | "")}
          className="border-line bg-bg text-fg hover:border-line-strong w-full appearance-none rounded-xl border py-2.5 pr-9 pl-3.5 text-sm transition-colors"
        >
          <option value="">{all}</option>
          {options.map((o) => (
            <option key={o} value={o}>
              {labels[o]}
            </option>
          ))}
        </select>
      </div>
    </div>
  );
}

export function QuestionExplorer({ items }: { items: QuestionSummary[] }) {
  const [filters, setFilters] = useState<Filters>(EMPTY_FILTERS);
  const results = useMemo(() => filterQuestions(items, filters), [items, filters]);
  // chip counts follow every filter except the verdict itself; shown for one set only, the sets are never added up
  const base = useMemo(() => filterQuestions(items, { ...filters, verdict: "" }), [items, filters]);
  const id = useId();
  const set = (patch: Partial<Filters>) => setFilters((f) => ({ ...f, ...patch }));
  const active = Object.values(filters).some(Boolean);
  const chips: { value: Filters["verdict"]; label: string; count: number }[] = [
    { value: "", label: "Todas", count: base.length },
    ...VERDICTS.map((v) => ({
      value: v,
      label: VERDICT_LABELS[v],
      count: base.filter((q) => q.verdict === v).length,
    })),
  ];

  return (
    <div>
      <form
        role="search"
        aria-label="Filtrar preguntas"
        onSubmit={(e) => e.preventDefault()}
        className="rounded-card border-line bg-surface shadow-card border p-4 sm:p-5"
      >
        <label htmlFor={`${id}-q`} className="text-muted mb-1.5 block text-xs">
          Buscar
        </label>
        <input
          id={`${id}-q`}
          type="search"
          value={filters.query}
          onChange={(e) => set({ query: e.target.value })}
          placeholder="Por palabra o número: multa, UIT, Q11…"
          className="border-line bg-bg text-fg placeholder:text-muted hover:border-line-strong focus:border-accent w-full rounded-xl border px-4 py-3 transition-colors"
        />
        <div className="mt-4 grid gap-3 sm:grid-cols-3">
          <Select
            label="Set"
            all="Los dos sets"
            value={filters.set}
            options={SETS}
            labels={SET_LABELS}
            onChange={(v) => set({ set: v })}
          />
          <Select
            label="Tipo"
            all="Todos los tipos"
            value={filters.type}
            options={QUESTION_TYPES}
            labels={TYPE_LABELS}
            onChange={(v) => set({ type: v })}
          />
          <Select
            label="Capa del fallo"
            all="Cualquier capa"
            value={filters.layer}
            options={LAYERS}
            labels={LAYER_LABELS}
            onChange={(v) => set({ layer: v })}
          />
        </div>
        <div className="mt-4 flex flex-wrap items-center gap-2" role="group" aria-label="Veredicto">
          {chips.map((c) => {
            const on = filters.verdict === c.value;
            return (
              <button
                key={c.value || "all"}
                type="button"
                aria-pressed={on}
                onClick={() => set({ verdict: c.value })}
                className={cx(
                  "inline-flex items-center gap-2 rounded-full border px-3.5 py-1.5 text-sm transition",
                  on
                    ? "border-fg bg-fg text-bg"
                    : "border-line text-muted hover:border-line-strong hover:text-fg",
                )}
              >
                {c.value && (
                  <span
                    aria-hidden="true"
                    className={cx("size-2 rounded-full", VERDICT_TONE[c.value])}
                  />
                )}
                {c.label}
                {filters.set && <span className="font-mono text-xs">{c.count}</span>}
              </button>
            );
          })}
        </div>
      </form>

      <div className="text-muted mt-6 flex min-h-9 items-center justify-between text-sm">
        <p aria-live="polite">
          <span className="text-fg font-medium">{results.length}</span> de {items.length} preguntas
        </p>
        {active && (
          <button
            type="button"
            onClick={() => setFilters(EMPTY_FILTERS)}
            className="text-accent hover:bg-accent-soft rounded-full px-3 py-1.5 transition-colors"
          >
            Limpiar filtros
          </button>
        )}
      </div>

      {results.length === 0 ? (
        <p className="rounded-card border-line-strong text-muted mt-4 border border-dashed p-10 text-center">
          Ninguna pregunta coincide con los filtros.
        </p>
      ) : (
        <ul className="mt-3 grid gap-4 md:grid-cols-2">
          {results.map((q) => (
            <li key={q.key} className="min-w-0">
              <Link
                href={`/preguntas/${q.key}/`}
                className="group rounded-card border-line bg-surface shadow-card hover:border-line-strong hover:shadow-lift relative flex h-full flex-col overflow-hidden border p-5 transition duration-300 hover:-translate-y-0.5 sm:p-6"
              >
                <span
                  aria-hidden="true"
                  className={cx(
                    "absolute inset-y-0 left-0 w-1 opacity-70",
                    VERDICT_TONE[q.verdict],
                  )}
                />
                <span className="flex items-start justify-between gap-3">
                  <span className="text-bronze pt-0.5 font-mono text-xs">
                    Q{q.id} <span className="text-muted">· {SET_LABELS[q.set]}</span>
                  </span>
                  <VerdictBadge verdict={q.verdict} />
                </span>
                <span className="text-fg mt-3 leading-relaxed">{q.question}</span>
                <span className="mt-auto flex flex-wrap items-center gap-1.5 pt-5">
                  <Tag>{TYPE_LABELS[q.type]}</Tag>
                  {q.layer && <Tag>Capa: {LAYER_LABELS[q.layer]}</Tag>}
                  <span
                    aria-hidden="true"
                    className="text-accent ml-auto opacity-0 transition duration-300 group-hover:translate-x-0.5 group-hover:opacity-100"
                  >
                    →
                  </span>
                </span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
