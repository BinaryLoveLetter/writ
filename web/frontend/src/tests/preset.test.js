import { describe, it, expect, beforeEach, vi } from "vitest";
import { setActivePinia, createPinia } from "pinia";
import { usePresetStore } from "../stores/preset";

vi.mock("../utils/axios", () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
  },
}));

import axios from "../utils/axios";

describe("Preset Store", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    vi.clearAllMocks();
  });

  it("should initialize with empty state", () => {
    const store = usePresetStore();
    expect(store.allPresets).toBeNull();
    expect(store.genres).toEqual({});
    expect(store.writingStyles).toEqual([]);
    expect(store.characterTemplates).toEqual([]);
    expect(store.loading).toBe(false);
  });

  it("should fetch all presets and populate state", async () => {
    const mockData = {
      genres: { fantasy: { label: "玄幻" }, urban: { label: "都市" } },
      writing_styles: [{ key: "hot", label: "热血爽文" }],
      character_templates: { protagonist: { label: "主角" } },
      plot_structures: [{ key: "three_act", label: "三幕式" }],
      volume_presets: {},
      thrill_density: {},
      quality_thresholds: {},
      export_formats: [],
    };
    axios.get.mockResolvedValueOnce({ data: { data: mockData } });

    const store = usePresetStore();
    await store.fetchAll();

    expect(axios.get).toHaveBeenCalledWith("/presets/all");
    expect(store.genres).toEqual(mockData.genres);
    expect(store.writingStyles).toEqual(mockData.writing_styles);
    expect(store.characterTemplates).toEqual(mockData.character_templates);
    expect(store.plotStructures).toEqual(mockData.plot_structures);
    expect(store.loading).toBe(false);
  });

  it("should handle fetchAll error gracefully", async () => {
    axios.get.mockRejectedValueOnce(new Error("Network error"));

    const store = usePresetStore();
    await expect(store.fetchAll()).rejects.toThrow("Network error");
    expect(store.loading).toBe(false);
  });

  it("should fetch genres", async () => {
    const mockGenres = { fantasy: { label: "玄幻" } };
    axios.get.mockResolvedValueOnce({ data: { data: mockGenres } });

    const store = usePresetStore();
    await store.fetchGenres();

    expect(axios.get).toHaveBeenCalledWith("/presets/genres");
    expect(store.genres).toEqual(mockGenres);
  });

  it("should fetch world settings for a genre", async () => {
    const mockWorldSetting = { template: "修仙世界", power_system: "灵气体系" };
    axios.get.mockResolvedValueOnce({ data: { data: mockWorldSetting } });

    const store = usePresetStore();
    const result = await store.fetchWorldSettings("玄幻");

    expect(axios.get).toHaveBeenCalledWith("/presets/world-settings/玄幻");
    expect(result).toEqual(mockWorldSetting);
  });

  it("should return empty object on fetchWorldSettings error", async () => {
    axios.get.mockRejectedValueOnce(new Error("Not found"));

    const store = usePresetStore();
    const result = await store.fetchWorldSettings("nonexistent");

    expect(result).toEqual({});
  });

  it("should quick setup for a genre", async () => {
    const mockSetup = {
      recommended_writing_style: "热血爽文",
      recommended_plot_structure: "三幕式",
      recommended_thrill_density: "标准节奏",
    };
    axios.get.mockResolvedValueOnce({ data: { data: mockSetup } });

    const store = usePresetStore();
    const result = await store.quickSetup("玄幻");

    expect(axios.get).toHaveBeenCalledWith("/presets/quick-setup/玄幻");
    expect(result).toEqual(mockSetup);
  });

  it("should return empty object on quickSetup error", async () => {
    axios.get.mockRejectedValueOnce(new Error("Server error"));

    const store = usePresetStore();
    const result = await store.quickSetup("unknown");

    expect(result).toEqual({});
  });
});
