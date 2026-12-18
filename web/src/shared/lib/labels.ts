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

/** Names of the automatic checks. The raw and full variants look at the answer before and after the code's notes. */
export const CHECK_LABELS: Record<string, string> = {
  "must_say(full)": "Falta un término obligatorio",
  "must_say(raw)": "Falta un término obligatorio",
  retrieval: "Una fuente esperada no se recuperó",
  citation: "Una fuente esperada no se citó",
  coverage: "La cobertura declarada no es la esperada",
};

/** The log and the workbooks write a verdict as an icon. */
export const VERDICT_BY_ICON: Record<string, Verdict | undefined> = { "✅": "ok", "⚠️": "partial", "❌": "fail" };
