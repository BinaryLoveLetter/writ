import { describe, expect, it } from "vitest";
import { presetStateFromAllResponse } from "../utils/presetStoreData";

describe("presetStoreData state utils", () => {
  it("derives preset store state from the all-presets response", () => {
    const allPresets = {
      genres: { fantasy: { label: "玄幻" } },
      writing_styles: [{ key: "hot", label: "热血爽文" }],
      character_templates: { protagonist: { label: "主角" } },
      plot_structures: [{ key: "three_act" }],
      volume_presets: { short: { total_chapters: 10 } },
      thrill_density: { standard: { label: "标准" } },
      quality_thresholds: { min_score: 80 },
      export_formats: ["txt"],
      observation_case_outlines: [{ chapter_number: 1, title: "抢走橡皮" }],
      observation_concept_cards: [{ concept_name: "同伴排斥" }],
    };

    expect(presetStateFromAllResponse({ data: allPresets })).toEqual({
      allPresets,
      genres: allPresets.genres,
      writingStyles: allPresets.writing_styles,
      characterTemplates: allPresets.character_templates,
      plotStructures: allPresets.plot_structures,
      volumePresets: allPresets.volume_presets,
      thrillDensity: allPresets.thrill_density,
      qualityThresholds: allPresets.quality_thresholds,
      exportFormats: allPresets.export_formats,
      observationCaseOutlines: allPresets.observation_case_outlines,
      observationConceptCards: allPresets.observation_concept_cards,
    });
  });
});
