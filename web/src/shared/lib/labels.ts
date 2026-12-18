import type { Decision, Layer, QuestionSet, QuestionType, Verdict } from "@/shared/data/schema";

export const SET_LABELS: Record<QuestionSet | "blind", string> = {
  dev: "Set de desarrollo",
  demo: "Set de demo",
  blind: "Set ciego",
};

export const TYPE_LABELS: Record<QuestionType, string> = {
  norm: "Norma",
  guide: "Guía",
  table: "Tabla",
  table_ocr_expected_fail: "Tabla escaneada",
  calc: "Cálculo",
  cross_doc: "Varios documentos",
  partial: "Cobertura parcial",
  false_premise: "Premisa falsa",
  out_of_scope: "Fuera de alcance",
};

export const LAYER_LABELS: Record<Layer, string> = {
  extraction: "Extracción",
  chunking: "Fragmentación",
  retrieval: "Recuperación",
  generation: "Generación",
};

export const VERDICT_LABELS: Record<Verdict, string> = { ok: "Acierto", partial: "Parcial", fail: "Fallo" };

export const DECISION_LABELS: Record<Decision, string> = { adopted: "Adoptado", rejected: "Descartado" };
