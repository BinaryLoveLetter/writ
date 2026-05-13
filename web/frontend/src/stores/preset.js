import { defineStore } from "pinia";
import { ref } from "vue";
import axios from "../utils/axios";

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
  const loading = ref(false);

  async function fetchAll() {
    loading.value = true;
    try {
      const res = await axios.get("/presets/all");
      const data = res.data.data || res.data;
      allPresets.value = data;
      if (data.genres) genres.value = data.genres;
      if (data.writing_styles) writingStyles.value = data.writing_styles;
      if (data.character_templates)
        characterTemplates.value = data.character_templates;
      if (data.plot_structures) plotStructures.value = data.plot_structures;
      if (data.volume_presets) volumePresets.value = data.volume_presets;
      if (data.thrill_density) thrillDensity.value = data.thrill_density;
      if (data.quality_thresholds)
        qualityThresholds.value = data.quality_thresholds;
      if (data.export_formats) exportFormats.value = data.export_formats;
    } finally {
      loading.value = false;
    }
  }

  async function fetchGenres() {
    try {
      const res = await axios.get("/presets/genres");
      genres.value = res.data.data || {};
    } catch (error) {
      console.error("获取题材预设失败:", error);
    }
  }

  async function fetchWorldSettings(genre) {
    try {
      const res = await axios.get(`/presets/world-settings/${genre}`);
      return res.data.data || {};
    } catch (error) {
      console.error("获取世界观模板失败:", error);
      return {};
    }
  }

  async function quickSetup(genre) {
    try {
      const res = await axios.get(`/presets/quick-setup/${genre}`);
      return res.data.data || {};
    } catch (error) {
      console.error("快速配置失败:", error);
      return {};
    }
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
    loading,
    fetchAll,
    fetchGenres,
    fetchWorldSettings,
    quickSetup,
  };
});
