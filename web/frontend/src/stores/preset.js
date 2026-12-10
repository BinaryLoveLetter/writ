import { defineStore } from "pinia";
import { ref } from "vue";
import axios from "../utils/axios";
import {
  presetGenresFromResponse,
  presetOptionalObjectFromResponse,
  presetStateFromAllResponse,
} from "../utils/presetStoreData";

export const usePresetStore = defineStore("preset", () => {
  const allPresets = ref(null);
  const genres = ref({});
  const writingStyles = ref([]);
  const characterTemplates = ref([]);
  const plotStructures = ref([]);
  const volumePresets = ref([]);
  const thrillDensity = ref([]);
  const qualityThresholds = ref([]);
  const exportFormats = ref([]);
  const observationCaseOutlines = ref([]);
  const observationConceptCards = ref([]);
  const loading = ref(false);

  async function fetchAll() {
    loading.value = true;
    try {
      const res = await axios.get("/presets/all");
      const state = presetStateFromAllResponse(res.data);
      allPresets.value = state.allPresets;
      if (state.genres) genres.value = state.genres;
      if (state.writingStyles) writingStyles.value = state.writingStyles;
      if (state.characterTemplates)
        characterTemplates.value = state.characterTemplates;
      if (state.plotStructures) plotStructures.value = state.plotStructures;
      if (state.volumePresets) volumePresets.value = state.volumePresets;
      if (state.thrillDensity) thrillDensity.value = state.thrillDensity;
      if (state.qualityThresholds)
        qualityThresholds.value = state.qualityThresholds;
      if (state.exportFormats) exportFormats.value = state.exportFormats;
      observationCaseOutlines.value = state.observationCaseOutlines || [];
      observationConceptCards.value = state.observationConceptCards || [];
    } finally {
      loading.value = false;
    }
  }

  async function fetchGenres() {
    try {
      const res = await axios.get("/presets/genres");
      genres.value = presetGenresFromResponse(res.data);
    } catch (error) {
      console.error("获取题材预设失败:", error);
    }
  }

  async function fetchWorldSettings(genre) {
    try {
      const res = await axios.get(`/presets/world-settings/${genre}`);
      return presetOptionalObjectFromResponse(res.data);
    } catch (error) {
      console.error("获取世界观模板失败:", error);
      return {};
    }
  }

  async function quickSetup(genre) {
    try {
      const res = await axios.get(`/presets/quick-setup/${genre}`);
      return presetOptionalObjectFromResponse(res.data);
    } catch (error) {
      console.error("快速配置失败:", error);
      return {};
    }
  }

  async function applyObservationCaseOutlines(
    novelId,
    replaceExisting = false,
  ) {
    const query = replaceExisting ? "?replace_existing=true" : "";
    const res = await axios.post(
      `/presets/observation-case-outlines/apply/${novelId}${query}`,
    );
    return presetOptionalObjectFromResponse(res.data);
  }

  return {
    allPresets,
    genres,
    writingStyles,
    characterTemplates,
    plotStructures,
    volumePresets,
    thrillDensity,
    qualityThresholds,
    exportFormats,
    observationCaseOutlines,
    observationConceptCards,
    loading,
    fetchAll,
    fetchGenres,
    fetchWorldSettings,
    quickSetup,
    applyObservationCaseOutlines,
  };
});
