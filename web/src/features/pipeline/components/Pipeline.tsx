import { Circle, HardDrive, Library, MessageCircleQuestion, TriangleAlert } from "lucide-react";
import Link from "next/link";

import type { Meta } from "@/shared/data/schema";
import { runConfig } from "@/shared/lib/config";
import { Card, ExternalLink, Section, Tag } from "@/shared/ui";
import { STEP_ICONS } from "@/shared/ui/icons";

type Step = { title: string; detail: string; chips?: string[] };

/**
 * A vertical flow that lights up step by step while it scrolls through the viewport (CSS scroll timelines, globals.css
 * .flow-*). Without support, or with reduced motion, everything is shown lit.
 */
function Flow({ label, steps, start = 1 }: { label: string; steps: Step[]; start?: number }) {
  return (
    <ol aria-label={label} className="flow relative grid gap-5 pl-14 sm:pl-20">
      <span
        aria-hidden="true"
        className="bg-line absolute top-3 bottom-3 left-[1.15rem] w-0.5 rounded-full sm:left-[1.65rem]"
      />
      <span
        aria-hidden="true"
        className="flow-rail bg-accent absolute top-3 bottom-3 left-[1.15rem] w-0.5 origin-top rounded-full sm:left-[1.65rem]"
      />
      {steps.map((s, i) => {
        const Icon = STEP_ICONS[s.title] ?? Circle;
        return (
          <li key={s.title} className="relative min-w-0">
            <span
              aria-hidden="true"
              className="flow-node border-accent bg-accent-soft text-accent absolute top-4 -left-14 grid size-10 place-items-center rounded-full border-2 sm:-left-20 sm:size-14"
            >
              <Icon className="size-[18px] sm:size-6" strokeWidth={1.75} />
            </span>
            <Card className="reveal">
              <h3 className="flex items-baseline gap-2.5 font-semibold">
                <span className="text-bronze font-mono text-xs">
                  {String(start + i).padStart(2, "0")}
                </span>
                {s.title}
              </h3>
              <p className="text-muted mt-2 text-sm leading-relaxed">{s.detail}</p>
              {s.chips && (
                <ul className="mt-4 flex flex-wrap gap-1.5">
                  {s.chips.map((chip) => (
                    <li key={chip} className="min-w-0 break-words">
                      <Tag>{chip}</Tag>
                    </li>
                  ))}
                </ul>
              )}
            </Card>
          </li>
        );
      })}
    </ol>
  );
}

export function Pipeline({ meta }: { meta: Meta }) {
  const c = runConfig(meta.config);
  const indexed = meta.corpus.filter((d) => d.indexed);
  const ingest: Step[] = [
    {
      title: "Extracción",
      detail:
        "El texto se lee con pdfplumber, columna por columna donde hace falta. Las tablas se extraen aparte, con el párrafo que las introduce. Solo los escaneados y las páginas sin texto pasan por OCR.",
      chips: [`${indexed.length} documentos`, "pdfplumber", "Tesseract"],
    },
    {
      title: "Limpieza",
      detail:
        "Se repone el ° que el OCR lee como 9, se separan las llamadas a notas al pie y se enmascaran los datos personales de los ejemplos.",
    },
    {
      title: "Fragmentación",
      detail:
        "Cada fragmento lleva su ruta (documento, capítulo, artículo) y sus páginas. Cada tabla es un fragmento propio.",
      chips: [`${meta.chunks_total} fragmentos`],
    },
    {
      title: "Índice",
      detail: "Cada fragmento se convierte en un vector y se guarda en Chroma, en el disco local.",
      chips: [c.embedding, "Chroma"],
    },
  ];
  const query: Step[] = [
    {
      title: "Búsqueda por significado",
      detail: `La pregunta se convierte en vector y se comparan todos los fragmentos, sin índice aproximado. Quedan los ${c.candidates} más cercanos.`,
      chips: ["búsqueda exacta", `${c.candidates} candidatos`],
    },
    {
      title: "Reordenamiento",
      detail: `Un segundo modelo lee la pregunta junto a cada candidato y los reordena. Pasan los ${c.topK} mejores, con un máximo de ${c.maxPerDoc} por documento, y hasta ${c.maxExtra} extra.`,
      chips: [c.reranker, `top-${c.topK}`],
    },
    {
      title: "Cálculo por código",
      detail:
        "Si la pregunta pide el impuesto anual del RMT sobre una renta, lo calcula el código y no el modelo. Si pregunta por las tasas, se añaden los fragmentos que las traen.",
    },
    {
      title: "Respuesta",
      detail:
        "El modelo responde solo con los fragmentos que recibe, cita cada afirmación y dice qué parte no cubren los documentos.",
      chips: [
        c.llm,
        "Ollama",
        `temperatura ${c.temperature}`,
        `seed ${c.seed}`,
        `contexto ${c.numCtx}`,
      ],
    },
    {
      title: "Citas por código",
      detail:
        "El código compara cada cita con los fragmentos recuperados, la escribe en su forma exacta y añade el aviso final.",
    },
  ];

  return (
    <div>
      <Section
        id="preparar"
        eyebrow="Una vez"
        icon={HardDrive}
        title={
          <>
            Del PDF <em>al índice</em>
          </>
        }
        lead={
          <>
            Aquí está lo difícil de este proyecto. Los problemas, con sus cifras, en{" "}
            <Link href="/pdf-dificiles/" className="text-accent underline underline-offset-4">
              PDF difíciles
            </Link>
            .
          </>
        }
      >
        <Flow label="Preparación de los documentos" steps={ingest} />
      </Section>

      <Section
        id="responder"
        eyebrow="En cada pregunta"
        icon={MessageCircleQuestion}
        title={
          <>
            De la pregunta <em>a la cita</em>
          </>
        }
        lead="Todo corre en una computadora local, sin APIs externas."
      >
        <Flow label="Respuesta a una pregunta" steps={query} start={ingest.length + 1} />
      </Section>

      <Section
        id="corpus"
        eyebrow="Corpus"
        icon={Library}
        title={
          <>
            Documentos <em>públicos</em>
          </>
        }
        lead="Un solo tema, el Régimen MYPE Tributario. Los escaneados son de prueba: se hicieron desde el PDF oficial para poder medir el OCR."
      >
        <ul className="divide-line rounded-card border-line bg-surface shadow-card divide-y overflow-hidden border">
          {meta.corpus.map((d) => (
            <li
              key={d.num}
              className="grid gap-3 p-5 sm:grid-cols-[1fr_auto] sm:items-center sm:gap-6"
            >
              <div className="min-w-0">
                <p className="leading-snug font-medium">
                  <span className="text-bronze mr-2 font-mono text-xs">#{d.num}</span>
                  {d.title}
                </p>
                <div className="text-muted mt-2 flex flex-wrap items-center gap-1.5 text-sm">
                  <span className="mr-1">
                    {d.pages} {d.pages === 1 ? "página" : "páginas"}
                    {d.indexed && ` · ${d.chunks} fragmentos`}
                  </span>
                  {d.scanned && <Tag>Escaneado de prueba</Tag>}
                  {d.columns && <Tag>Columnas</Tag>}
                  {!d.indexed && <Tag>Solo para medir, no se indexa</Tag>}
                </div>
              </div>
              <span className="text-sm">
                <ExternalLink href={d.url}>PDF oficial</ExternalLink>
              </span>
            </li>
          ))}
        </ul>
      </Section>

      <Section id="limites" eyebrow="Límites" icon={TriangleAlert} title="Lo que no hace bien">
        <ul className="grid gap-4 md:grid-cols-3">
          <li>
            <Card className="text-muted h-full text-sm leading-relaxed">
              <h3 className="text-fg mb-2 text-base font-semibold">Premisas falsas</h3>
              Suele no corregir una pregunta que parte de un dato falso, aunque la fuente esté en el
              contexto.
            </Card>
          </li>
          <li>
            <Card className="text-muted h-full text-sm leading-relaxed">
              <h3 className="text-fg mb-2 text-base font-semibold">
                Cabeceras de tablas escaneadas
              </h3>
              Si el OCR pierde la cabecera, las cifras quedan sin significado y la respuesta puede
              ser falsa.
            </Card>
          </li>
          <li>
            <Card className="text-muted h-full text-sm leading-relaxed">
              <h3 className="text-fg mb-2 text-base font-semibold">Solo estos documentos</h3>
              No conoce otras normas ni cambios posteriores. No reemplaza el texto oficial ni a un
              contador.
            </Card>
          </li>
        </ul>
      </Section>
    </div>
  );
}
