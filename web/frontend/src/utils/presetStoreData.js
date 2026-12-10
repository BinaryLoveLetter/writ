export function presetResponseData(responseData, fallback = {}) {
  return responseData?.data || responseData || fallback;
}

export function presetGenresFromResponse(responseData) {
  return presetResponseData(responseData, {});
}

export function presetOptionalObjectFromResponse(responseData) {
  return presetResponseData(responseData, {});
}

export function presetStateFromAllResponse(responseData) {
  const data = presetResponseData(responseData, {});
  return {
    allPresets: data,
    genres: data.genres,
    writingStyles: data.writing_styles,
    characterTemplates: data.character_templates,
    plotStructures: data.plot_structures,
    volumePresets: data.volume_presets,
    thrillDensity: data.thrill_density,
    qualityThresholds: data.quality_thresholds,
    exportFormats: data.export_formats,
    observationCaseOutlines: data.observation_case_outlines || [],
    observationConceptCards: data.observation_concept_cards || [],
  };
}
