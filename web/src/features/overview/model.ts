import { LAYERS, type Layer, type Question, type QuestionSet } from "@/shared/data/schema";

export type LayerLosses = { layer: Layer; sets: Record<QuestionSet, Question[]> };

/** The questions that were not a full success, by the layer that lost them and by set, in pipeline order. */
export function lossesByLayer(questions: Question[]): LayerLosses[] {
  const of = (layer: Layer, set: QuestionSet) =>
    questions.filter((q) => q.layer === layer && q.set === set);
  return LAYERS.map((layer) => ({
    layer,
    sets: { dev: of(layer, "dev"), demo: of(layer, "demo") },
  }));
}
