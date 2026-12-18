import { ClipboardCheck } from "lucide-react";
import type { Metadata } from "next";

import { Evaluation } from "@/features/evaluation";
import { getSiteData } from "@/shared/data";
import { PageHeader } from "@/shared/ui";
import { Page } from "@/shared/ui/PageTransition";

export const metadata: Metadata = {
  title: "Evaluación",
  description:
    "Resultados de los tres sets por separado, por tipo y por capa, con sus advertencias.",
};

export default function EvaluationPage() {
  return (
    <Page>
      <PageHeader
        icon={ClipboardCheck}
        eyebrow="Resultados · tipos · capas"
        title={
          <>
            Evaluado <em>a mano</em>
          </>
        }
        lead="Qué acierta y qué falla el sistema, con la advertencia de cada set delante de sus cifras."
      />
      <Evaluation data={getSiteData()} />
    </Page>
  );
}
