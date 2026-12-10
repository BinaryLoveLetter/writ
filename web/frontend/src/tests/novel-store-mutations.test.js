import { describe, expect, it } from "vitest";
import {
  getStoreAxios,
  queueStoreDeleteResponse,
  queueStoreGetResponse,
  queueStorePostResponse,
  setupPiniaStoreTest,
} from "./store-test-utils";
import { useNovelStore } from "../stores/novel";

describe("Novel Store mutations", () => {
  setupPiniaStoreTest();

  it("should create a novel and refresh list", async () => {
    const newNovel = { title: "新小说", genre: "仙侠" };
    const mockResponse = {
      data: { novel_id: "3", title: "新小说", genre: "仙侠" },
    };
    queueStorePostResponse(mockResponse);
    queueStoreGetResponse([]);

    const store = useNovelStore();
    await store.createNovel(newNovel);

    const axios = getStoreAxios();
    expect(axios.post).toHaveBeenCalledWith("/novels/", newNovel);
    expect(axios.get).toHaveBeenCalledWith("/novels/");
  });

  it("should delete a novel", async () => {
    queueStoreGetResponse([{ id: "1", title: "测试" }]);

    const store = useNovelStore();
    await store.fetchNovels(true);
    expect(store.novels.length).toBe(1);

    queueStoreDeleteResponse();
    await store.deleteNovel("1");

    const axios = getStoreAxios();
    expect(axios.delete).toHaveBeenCalledWith("/novels/1");
    expect(store.novels.length).toBe(0);
  });
});
