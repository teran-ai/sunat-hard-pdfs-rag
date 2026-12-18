import { MessagesSquare } from "lucide-react";
import type { Metadata } from "next";

import { QuestionExplorer, toSummaries } from "@/features/questions";
import { getSiteData } from "@/shared/data";
import { PageHeader } from "@/shared/ui";
import { Page } from "@/shared/ui/PageTransition";

export const metadata: Metadata = {
  title: "Preguntas",
  description:
    "Las preguntas de evaluación, con la respuesta del sistema, sus citas, los fragmentos y el veredicto.",
};

export default function QuestionsPage() {
  const { questions } = getSiteData();
  return (
    <Page>
      <PageHeader
        icon={MessagesSquare}
        eyebrow={`${questions.length} preguntas · dos sets`}
        title={
          <>
            Todas las <em>preguntas</em>
          </>
        }
        lead="Abre una para ver la respuesta, sus citas con enlace al PDF oficial, los fragmentos que recibió el modelo y, si falló, en qué capa."
      />
      <QuestionExplorer items={toSummaries(questions)} />
    </Page>
  );
}
