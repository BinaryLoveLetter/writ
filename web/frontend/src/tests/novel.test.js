import { describe, it, expect } from "vitest";
import {
  getStoreAxios,
  queueStoreGetResponse,
  setupPiniaStoreTest,
} from "./store-test-utils";
import { useNovelStore } from "../stores/novel";

describe("Novel Store", () => {
  setupPiniaStoreTest();

  it("should initialize with empty state", () => {
    const store = useNovelStore();
    expect(store.novels).toEqual([]);
    expect(store.currentNovel).toBeNull();
    expect(store.loading).toBe(false);
  });

  it("should fetch novels and update state", async () => {
    const mockNovels = [
      { id: "1", title: "测试小说", genre: "玄幻" },
      { id: "2", title: "另一本", genre: "都市" },
    ];
    queueStoreGetResponse(mockNovels);

    const store = useNovelStore();
    const result = await store.fetchNovels(true);

    const axios = getStoreAxios();
    expect(axios.get).toHaveBeenCalledWith("/novels/");
    expect(store.novels).toEqual(mockNovels);
    expect(result).toEqual(mockNovels);
  });

  it("should fetch novels from flat responses", async () => {
    const mockNovels = [{ id: "1", title: "扁平响应小说", genre: "玄幻" }];
    const axios = getStoreAxios();
    axios.get.mockResolvedValueOnce({ data: mockNovels });

    const store = useNovelStore();
    const result = await store.fetchNovels(true);

    expect(store.novels).toEqual(mockNovels);
    expect(result).toEqual(mockNovels);
  });

  it("should fetch novel by id", async () => {
    const mockNovel = { id: "1", title: "测试小说", genre: "玄幻" };
    queueStoreGetResponse(mockNovel);

    const store = useNovelStore();
    const result = await store.fetchNovelById("1");

    const axios = getStoreAxios();
    expect(axios.get).toHaveBeenCalledWith("/novels/1");
    expect(store.currentNovel).toEqual(mockNovel);
    expect(result).toEqual(mockNovel);
  });

  it("should not refetch if novels already loaded", async () => {
    queueStoreGetResponse([{ id: "1", title: "已有" }]);

    const store = useNovelStore();
    await store.fetchNovels();
    const axios = getStoreAxios();
    expect(axios.get).toHaveBeenCalledTimes(1);

    await store.fetchNovels();
    expect(axios.get).toHaveBeenCalledTimes(1);
  });

  it("保存参考设置后同步已打开小说，重新进入编辑器不会沿用旧模式", async () => {
    const store = useNovelStore();
    store.currentNovel = {
      id: "novel-1",
      reference_mode: "auto",
      reference_ids: [],
    };
    const axios = getStoreAxios();
    axios.put.mockResolvedValueOnce({ data: { success: true } });
    queueStoreGetResponse([
      { id: "novel-1", reference_mode: "off", reference_ids: "uuid-ref-a" },
    ]);

    await store.updateNovel("novel-1", {
      reference_mode: "off",
      reference_ids: ["uuid-ref-a"],
    });

    expect(store.currentNovel).toMatchObject({
      reference_mode: "off",
      reference_ids: ["uuid-ref-a"],
    });
  });
});
