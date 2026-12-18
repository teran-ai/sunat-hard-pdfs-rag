import type { Metadata } from "next";
import { notFound } from "next/navigation";

import { QuestionDetail } from "@/features/questions";
import { getSiteData } from "@/shared/data";
import { SET_LABELS } from "@/shared/lib/labels";
import { Page } from "@/shared/ui/PageTransition";

export const dynamicParams = false; // static export: only the exported questions exist

export function generateStaticParams() {
  return getSiteData().questions.map((q) => ({ key: q.key }));
}

export async function generateMetadata(props: PageProps<"/preguntas/[key]">): Promise<Metadata> {
  const { key } = await props.params;
  const q = getSiteData().questions.find((item) => item.key === key);
  return q ? { title: `Q${q.id} · ${SET_LABELS[q.set]}`, description: q.question } : {};
}

export default async function QuestionPage(props: PageProps<"/preguntas/[key]">) {
  const { key } = await props.params;
  const { questions, chunks, meta } = getSiteData();
  const index = questions.findIndex((q) => q.key === key);
  if (index < 0) notFound();
  return (
    <Page>
      <QuestionDetail
        question={questions[index]}
        chunks={chunks}
        corpus={meta.corpus}
        prev={questions[index - 1]}
        next={questions[index + 1]}
      />
    </Page>
  );
}
