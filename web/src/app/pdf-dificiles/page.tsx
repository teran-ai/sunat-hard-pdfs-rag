import { FileScan } from "lucide-react";
import type { Metadata } from "next";

import { HardPdfs } from "@/features/hard-pdfs";
import { getSiteData } from "@/shared/data";
import { PageHeader } from "@/shared/ui";
import { Page } from "@/shared/ui/PageTransition";

export const metadata: Metadata = {
  title: "PDF difíciles",
  description:
    "Qué se pierde al leer escaneados, columnas, tablas y notas al pie, y qué se arregló, con cifras.",
};

export default function HardPdfsPage() {
  return (
    <Page>
      <PageHeader
        icon={FileScan}
        eyebrow="Escaneados · columnas · tablas · notas"
        title={
          <>
            PDF <em>difíciles</em>
          </>
        }
        lead="Si la lectura del PDF pierde un dato, ningún modelo lo recupera después. Estos son los problemas encontrados, lo que se arregló y lo que no."
      />
      <HardPdfs data={getSiteData()} />
    </Page>
  );
}
