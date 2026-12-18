import { FlaskConical } from "lucide-react";
import type { Metadata } from "next";

import { Experiments } from "@/features/experiments";
import { getSiteData } from "@/shared/data";
import { PageHeader } from "@/shared/ui";
import { Page } from "@/shared/ui/PageTransition";

export const metadata: Metadata = {
  title: "Experimentos",
  description:
    "Los cambios que se probaron, adoptados y descartados, con su cifra antes y después y su causa.",
};

export default function ExperimentsPage() {
  return (
    <Page>
      <PageHeader
        icon={FlaskConical}
        eyebrow="Un cambio a la vez"
        title={
          <>
            Experimentos, <em>también los fallidos</em>
          </>
        }
        lead="Cada cambio se midió solo, contra la versión anterior. Tres cifras separadas por barras son aciertos, parciales y fallos."
      />
      <Experiments experiments={getSiteData().experiments} />
    </Page>
  );
}
