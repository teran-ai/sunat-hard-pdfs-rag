import Link from "next/link";

import { site } from "@/shared/config/site";
import { PageHeader } from "@/shared/ui";
import { Page } from "@/shared/ui/PageTransition";

export default function HomePage() {
  return (
    <Page>
      <PageHeader title={site.name} lead={site.description} />
      <Link href="/pdf-dificiles/" className="text-accent underline underline-offset-4">
        Ver los PDF difíciles
      </Link>
    </Page>
  );
}
