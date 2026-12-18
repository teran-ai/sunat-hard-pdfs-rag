import { Workflow } from "lucide-react";
import type { Metadata } from "next";

import { Pipeline } from "@/features/pipeline";
import { getSiteData } from "@/shared/data";
import { PageHeader } from "@/shared/ui";
import { Page } from "@/shared/ui/PageTransition";

export const metadata: Metadata = {
  title: "Pipeline",
  description:
    "Cómo pasa un PDF de la SUNAT a una respuesta con cita, con los modelos y parámetros usados.",
};

export default function PipelinePage() {
  return (
    <Page>
      <PageHeader
        icon={Workflow}
        eyebrow="Extracción · búsqueda · respuesta"
        title={
          <>
            Del PDF <em>a la respuesta</em>
          </>
        }
        lead="Los pasos, modelos y parámetros exactos con los que se generaron las respuestas de este sitio."
      />
      <Pipeline meta={getSiteData().meta} />
    </Page>
  );
}
