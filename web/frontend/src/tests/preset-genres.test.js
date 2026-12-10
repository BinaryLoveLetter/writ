import { describe, expect, it } from "vitest";
import {
  getStoreAxios,
  queueStoreGetResponse,
  setupPiniaStoreTest,
} from "./store-test-utils";
import { usePresetStore } from "../stores/preset";

describe("Preset Store genres", () => {
  setupPiniaStoreTest();

  it("should fetch genres", async () => {
    const mockGenres = { fantasy: { label: "玄幻" } };
    queueStoreGetResponse(mockGenres);

    const store = usePresetStore();
    await store.fetchGenres();

    const axios = getStoreAxios();
    expect(axios.get).toHaveBeenCalledWith("/presets/genres");
    expect(store.genres).toEqual(mockGenres);
  });
});
