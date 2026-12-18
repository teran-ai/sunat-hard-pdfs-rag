export const site = {
  name: "RAG de PDF difíciles de la SUNAT",
  shortName: "RAG PDF SUNAT",
  description:
    "Un RAG local y evaluado a mano sobre PDF difíciles de la SUNAT: escaneados, columnas y tablas. Las respuestas con sus citas, los fragmentos recuperados y en qué capa se pierde cada fallo.",
  /** Public address: social networks need absolute links to the share image. */
  url: "https://rag-sunat-pdf.vercel.app",
  repoUrl: "https://github.com/teran-ai/sunat-hard-pdfs-rag",
  // The repo is private: the link would be a 404 for visitors. Set to true the day it goes public.
  repoPublic: false as boolean,
  portfolioUrl: "https://carlosteran.vercel.app",
  author: "Carlos Terán",
} as const;

export const nav = [
  { href: "/", label: "Inicio" },
  { href: "/pdf-dificiles/", label: "PDF difíciles" },
  { href: "/preguntas/", label: "Preguntas" },
  { href: "/evaluacion/", label: "Evaluación" },
  { href: "/experimentos/", label: "Experimentos" },
  { href: "/pipeline/", label: "Pipeline" },
] as const;
