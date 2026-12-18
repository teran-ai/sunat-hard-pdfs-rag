import { Hand, Layers, Quote, Scale, Sigma, VolumeX } from "lucide-react";
import type { ReactNode } from "react";

import type { SiteData } from "@/shared/data/load";
import {
  LAYERS,
  QUESTION_TYPES,
  type Evaluation as EvaluationData,
  type Layer,
} from "@/shared/data/schema";
import { LAYER_LABELS, SET_LABELS, TYPE_LABELS } from "@/shared/lib/labels";
import { Card, Section, VerdictBar } from "@/shared/ui";
import { IconChip } from "@/shared/ui/icons";
import { Inline } from "@/shared/ui/RichText";

const CRITERIA = [
  {
    icon: Hand,
    title: "A mano",
    body: "Cada respuesta se compara con la esperada, que lleva su evidencia en el PDF oficial: acierto, parcial o fallo. Los controles automáticos solo orientan.",
  },
  {
    icon: VolumeX,
    title: "Callar también es fallar",
    body: "Decir «los documentos no cubren» cuando el dato sí está en los documentos es un fallo, aunque suene prudente.",
  },
  {
    icon: Quote,
    title: "La cita, aparte",
    body: "Una cita ausente o equivocada no cambia el veredicto: se cuenta como error de cita.",
  },
  {
    icon: Sigma,
    title: "Cifras pequeñas",
    body: "Son pocas preguntas. Los tipos con una o dos filas no permiten conclusiones.",
  },
];

const th =
  "border-b border-line-strong px-1 py-2 sm:px-2 text-right font-medium first:pl-0 first:text-left last:pr-0";
const td =
  "border-b border-line px-1 py-2 sm:px-2 text-right font-mono first:pl-0 first:text-left first:font-sans last:pr-0";

function TypeTable({ result, label }: { result: EvaluationData["dev" | "blind"]; label: string }) {
  return (
    <table className="w-full border-collapse text-sm">
      <caption className="pb-2 text-left font-semibold">
        Por tipo<span className="sr-only"> de pregunta, {label}</span>
      </caption>
      <thead>
        <tr className="text-xs">
          <th scope="col" className={th}>
            Tipo
          </th>
          <th scope="col" className={th}>
            Total
          </th>
          <th scope="col" className={`${th} text-ok`}>
            Aciertos
          </th>
          <th scope="col" className={`${th} text-partial`}>
            Parc.
          </th>
          <th scope="col" className={`${th} text-fail`}>
            Fallos
          </th>
        </tr>
      </thead>
      <tbody>
        {QUESTION_TYPES.map((t) => {
          const tally = result.by_type[t];
          return tally ? (
            <tr key={t}>
              <th scope="row" className={`${td} font-normal`}>
                {TYPE_LABELS[t]}
              </th>
              <td className={td}>{tally.questions}</td>
              <td className={td}>{tally.ok}</td>
              <td className={td}>{tally.partial}</td>
              <td className={td}>{tally.fail}</td>
            </tr>
          ) : null;
        })}
      </tbody>
    </table>
  );
}

function LayerTable({ layers, label }: { layers: Partial<Record<Layer, number>>; label: string }) {
  return (
    <table className="w-full border-collapse self-start text-sm">
      <caption className="pb-2 text-left font-semibold">
        Por capa<span className="sr-only"> donde se perdió la respuesta, {label}</span>
      </caption>
      <thead>
        <tr className="text-xs">
          <th scope="col" className={th}>
            Capa
          </th>
          <th scope="col" className={th}>
            Fallos y parciales
          </th>
        </tr>
      </thead>
      <tbody>
        {LAYERS.map((l) => (
          <tr key={l}>
            <th scope="row" className={`${td} font-normal`}>
              {LAYER_LABELS[l]}
            </th>
            <td className={td}>{layers[l] ?? 0}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function SetBlock({
  id,
  result,
  children,
}: {
  id: keyof EvaluationData;
  result: EvaluationData[keyof EvaluationData];
  children: ReactNode;
}) {
  const label = SET_LABELS[id];
  return (
    <section aria-labelledby={`set-${id}`}>
      <Card className="reveal grid gap-8 sm:p-8">
        <div>
          <h3 id={`set-${id}`} className="display text-2xl">
            {label}
          </h3>
          <p className="measure bg-partial-soft mt-3 rounded-lg px-4 py-3 text-sm leading-relaxed">
            <strong className="text-partial font-semibold">Advertencia: </strong>
            {result.caveat}
          </p>
        </div>
        <div className="grid gap-2">
          <VerdictBar label={`${result.questions} preguntas`} tally={result} emphasis />
          <p className="text-muted text-xs">
            Errores de cita: {result.citation_errors ?? "no se midieron en este set"}
          </p>
        </div>
        <div className="grid gap-8 lg:grid-cols-[1.6fr_1fr]">
          <TypeTable result={result} label={label} />
          {children}
        </div>
      </Card>
    </section>
  );
}

export function Evaluation({ data }: { data: Pick<SiteData, "evaluation"> }) {
  const { dev, demo, blind } = data.evaluation;
  return (
    <div>
      <Section
        id="resultados"
        eyebrow="Tres sets"
        icon={Layers}
        title={
          <>
            Cada set, <em>por separado</em>
          </>
        }
        lead="No hay un total: cada set mide algo distinto y tiene su propia advertencia."
      >
        <div className="grid gap-6">
          <SetBlock id="blind" result={blind}>
            <div className="border-fail/40 bg-fail-soft self-start rounded-xl border p-5 text-sm leading-relaxed">
              {/* the sentence of the README, as is; its code marks are the only thing left out */}
              <Inline text={blind.worst_failure.replaceAll("`", "")} />
            </div>
          </SetBlock>
          <SetBlock id="dev" result={dev}>
            <LayerTable layers={dev.by_layer} label={SET_LABELS.dev} />
          </SetBlock>
          <SetBlock id="demo" result={demo}>
            <LayerTable layers={demo.by_layer} label={SET_LABELS.demo} />
          </SetBlock>
        </div>
      </Section>

      <Section
        id="criterio"
        eyebrow="Criterio"
        icon={Scale}
        title={
          <>
            Cómo se <em>calificó</em>
          </>
        }
      >
        <ul className="grid gap-4 sm:grid-cols-2">
          {CRITERIA.map((c) => (
            <li key={c.title}>
              <Card className="reveal flex h-full gap-4">
                <IconChip icon={c.icon} />
                <div>
                  <h3 className="font-semibold">{c.title}</h3>
                  <p className="text-muted mt-2 text-sm leading-relaxed">{c.body}</p>
                </div>
              </Card>
            </li>
          ))}
        </ul>
      </Section>
    </div>
  );
}
