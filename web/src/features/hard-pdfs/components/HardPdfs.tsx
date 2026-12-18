import type { SiteData } from "@/shared/data/load";
import { Section } from "@/shared/ui";

import { mentionedDocs, starRows } from "../model";
import { ProblemCard } from "./ProblemCard";
import { StarCase } from "./StarCase";

export function HardPdfs({ data }: { data: Pick<SiteData, "hardPdfs" | "questions" | "meta"> }) {
  const { problems, star_case: star } = data.hardPdfs;
  const doc = data.meta.corpus.find((d) => d.doc_id === star.doc_id)!; // checked by integrityProblems
  return (
    <div>
      <StarCase star={star} rows={starRows(star, data.questions)} doc={doc} />
      <Section
        id="problemas"
        eyebrow="Antes y después"
        title={
          <>
            Lo que <em>sí se arregló</em>
          </>
        }
        lead="Cada arreglo se midió por separado. Se cuentan también los que no subieron el puntaje. Donde aparecen tres cifras seguidas, son aciertos · parciales · fallos del set de desarrollo."
      >
        <ul className="grid gap-5 md:grid-cols-2">
          {problems.map((p, i) => (
            <li key={p.id} className="min-w-0 last:odd:md:col-span-2">
              <ProblemCard problem={p} docs={mentionedDocs(p, data.meta.corpus)} num={i + 1} />
            </li>
          ))}
        </ul>
      </Section>
    </div>
  );
}
