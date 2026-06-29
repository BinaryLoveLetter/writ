import { describe, it, expect } from "vitest";
import {
  getStoreAxios,
  queueStoreGetError,
  queueStoreGetResponse,
  setupPiniaStoreTest,
} from "./store-test-utils";
import { usePresetStore } from "../stores/preset";

describe("Preset Store", () => {
  setupPiniaStoreTest();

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
    queueStoreGetResponse(mockData);

    const store = usePresetStore();
    await store.fetchAll();

    const axios = getStoreAxios();
    expect(axios.get).toHaveBeenCalledWith("/presets/all");
    expect(store.genres).toEqual(mockData.genres);
    expect(store.writingStyles).toEqual(mockData.writing_styles);
    expect(store.characterTemplates).toEqual(mockData.character_templates);
    expect(store.plotStructures).toEqual(mockData.plot_structures);
    expect(store.loading).toBe(false);
  });

  it("should fetch all presets from flat responses", async () => {
    const mockData = {
      genres: { xianxia: { label: "仙侠" } },
      writing_styles: [{ key: "classic", label: "古典" }],
    };
    const axios = getStoreAxios();
    axios.get.mockResolvedValueOnce({ data: mockData });

    const store = usePresetStore();
    await store.fetchAll();

    expect(store.allPresets).toEqual(mockData);
    expect(store.genres).toEqual(mockData.genres);
    expect(store.writingStyles).toEqual(mockData.writing_styles);
  });

  it("should handle fetchAll error gracefully", async () => {
    queueStoreGetError(new Error("Network error"));

    const store = usePresetStore();
    await expect(store.fetchAll()).rejects.toThrow("Network error");
    expect(store.loading).toBe(false);
  });
});
