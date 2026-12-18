import Link from "next/link";

import { PageHeader } from "@/shared/ui";
import { Page } from "@/shared/ui/PageTransition";

export default function NotFound() {
  return (
    <Page>
      <PageHeader title="Página no encontrada" lead="La dirección no existe en este sitio." />
      <Link href="/" className="text-accent underline underline-offset-2">
        Volver al inicio
      </Link>
    </Page>
  );
}
