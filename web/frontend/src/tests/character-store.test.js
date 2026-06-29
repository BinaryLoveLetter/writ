import { describe, expect, it } from "vitest";
import {
  getStoreAxios,
  queueStoreGetResponse,
  setupPiniaStoreTest,
} from "./store-test-utils";
import { useCharacterStore } from "../stores/character";

describe("Character Store", () => {
  setupPiniaStoreTest();

  it("fetches characters with optional novel id", async () => {
    const characters = [
      { id: "char-1", novel_id: "novel-1", name: "沈青" },
      { id: "char-2", novel_id: "novel-1", name: "陆白" },
    ];
    queueStoreGetResponse(characters);

    const store = useCharacterStore();
    const result = await store.fetchCharacters("novel-1");

    const axios = getStoreAxios();
    expect(axios.get).toHaveBeenCalledWith("/characters/", {
      params: { novel_id: "novel-1" },
    });
    expect(store.characters).toEqual(characters);
    expect(store.charactersByNovelId("novel-1")).toEqual(characters);
    expect(result).toEqual(characters);
    expect(store.loading).toBe(false);
  });

  it("fetches characters from flat responses", async () => {
    const characters = [{ id: "char-1", novel_id: "novel-1", name: "沈青" }];
    const axios = getStoreAxios();
    axios.get.mockResolvedValueOnce({ data: characters });

    const store = useCharacterStore();
    const result = await store.fetchCharacters();

    expect(axios.get).toHaveBeenCalledWith("/characters/", { params: {} });
    expect(store.characters).toEqual(characters);
    expect(result).toEqual(characters);
  });
});
