import { describe, expect, it } from "vitest";
import {
  getStoreAxios,
  queueStoreDeleteResponse,
  queueStoreGetResponse,
  queueStorePostResponse,
  setupPiniaStoreTest,
} from "./store-test-utils";
import { useCharacterStore } from "../stores/character";

describe("Character Store mutations", () => {
  setupPiniaStoreTest();

  it("creates characters without changing request contracts", async () => {
    const store = useCharacterStore();
    const axios = getStoreAxios();

    queueStorePostResponse({ success: true, data: { id: "char-1" } });
    queueStoreGetResponse([
      { id: "char-1", novel_id: "novel-1", name: "沈青" },
    ]);

    await expect(
      store.createCharacter("novel-1", { name: "沈青", role: "主角" }),
    ).resolves.toEqual({ success: true, data: { id: "char-1" } });
    expect(axios.post).toHaveBeenCalledWith("/characters/", {
      name: "沈青",
      role: "主角",
      novel_id: "novel-1",
    });
  });

  it("updates characters in local state", async () => {
    const store = useCharacterStore();
    const axios = getStoreAxios();

    store.characters = [{ id: "char-1", name: "旧名", role: "配角" }];
    axios.put.mockResolvedValueOnce({ data: { success: true } });

    await expect(
      store.updateCharacter("char-1", { name: "新名" }),
    ).resolves.toEqual({ success: true });
    expect(axios.put).toHaveBeenCalledWith("/characters/char-1", {
      name: "新名",
    });
    expect(store.characters).toEqual([
      { id: "char-1", name: "新名", role: "配角" },
    ]);
  });

  it("deletes characters and refreshes novel-scoped list", async () => {
    const store = useCharacterStore();
    const axios = getStoreAxios();

    queueStoreDeleteResponse();
    queueStoreGetResponse([]);
    await store.deleteCharacter("char-1", "novel-1");

    expect(axios.delete).toHaveBeenCalledWith("/characters/char-1");
    expect(store.characters).toEqual([]);
  });
});
