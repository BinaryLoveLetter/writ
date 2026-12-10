import { describe, expect, it } from "vitest";
import {
  getStoreAxios,
  queueStoreGetError,
  queueStoreGetResponse,
  setupPiniaStoreTest,
} from "./store-test-utils";
import { usePresetStore } from "../stores/preset";

describe("Preset Store setup actions", () => {
  setupPiniaStoreTest();

  it("should fetch world settings for a genre", async () => {
    const mockWorldSetting = { template: "修仙世界", power_system: "灵气体系" };
    queueStoreGetResponse(mockWorldSetting);

    const store = usePresetStore();
    const result = await store.fetchWorldSettings("玄幻");

    const axios = getStoreAxios();
    expect(axios.get).toHaveBeenCalledWith("/presets/world-settings/玄幻");
    expect(result).toEqual(mockWorldSetting);
  });

  it("should return empty object on fetchWorldSettings error", async () => {
    queueStoreGetError(new Error("Not found"));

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
    queueStoreGetResponse(mockSetup);

    const store = usePresetStore();
    const result = await store.quickSetup("玄幻");

    const axios = getStoreAxios();
    expect(axios.get).toHaveBeenCalledWith("/presets/quick-setup/玄幻");
    expect(result).toEqual(mockSetup);
  });

  it("should quick setup from flat responses", async () => {
    const mockSetup = {
      recommended_writing_style: "古典",
    };
    const axios = getStoreAxios();
    axios.get.mockResolvedValueOnce({ data: mockSetup });

    const store = usePresetStore();
    const result = await store.quickSetup("仙侠");

    expect(result).toEqual(mockSetup);
  });

  it("should return empty object on quickSetup error", async () => {
    queueStoreGetError(new Error("Server error"));

    const store = usePresetStore();
    const result = await store.quickSetup("unknown");

    expect(result).toEqual({});
  });
});
