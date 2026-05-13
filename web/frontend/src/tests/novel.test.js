import { describe, it, expect, beforeEach, vi } from "vitest";
import { setActivePinia, createPinia } from "pinia";
import { useNovelStore } from "../stores/novel";

vi.mock("../utils/axios", () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    delete: vi.fn(),
  },
}));

import axios from "../utils/axios";

describe("Novel Store", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    vi.clearAllMocks();
  });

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
    axios.get.mockResolvedValueOnce({ data: { data: mockNovels } });

    const store = useNovelStore();
    const result = await store.fetchNovels(true);

    expect(axios.get).toHaveBeenCalledWith("/novels/");
    expect(store.novels).toEqual(mockNovels);
    expect(result).toEqual(mockNovels);
  });

  it("should fetch novel by id", async () => {
    const mockNovel = { id: "1", title: "测试小说", genre: "玄幻" };
    axios.get.mockResolvedValueOnce({ data: { data: mockNovel } });

    const store = useNovelStore();
    const result = await store.fetchNovelById("1");

    expect(axios.get).toHaveBeenCalledWith("/novels/1");
    expect(store.currentNovel).toEqual(mockNovel);
    expect(result).toEqual(mockNovel);
  });

  it("should create a novel and refresh list", async () => {
    const newNovel = { title: "新小说", genre: "仙侠" };
    const mockResponse = {
      data: { novel_id: "3", title: "新小说", genre: "仙侠" },
    };
    axios.post.mockResolvedValueOnce({ data: mockResponse });
    axios.get.mockResolvedValueOnce({ data: { data: [] } });

    const store = useNovelStore();
    await store.createNovel(newNovel);

    expect(axios.post).toHaveBeenCalledWith("/novels/", newNovel);
    expect(axios.get).toHaveBeenCalledWith("/novels/");
  });

  it("should not refetch if novels already loaded", async () => {
    axios.get.mockResolvedValueOnce({
      data: { data: [{ id: "1", title: "已有" }] },
    });

    const store = useNovelStore();
    await store.fetchNovels();
    expect(axios.get).toHaveBeenCalledTimes(1);

    await store.fetchNovels();
    expect(axios.get).toHaveBeenCalledTimes(1);
  });

  it("should delete a novel", async () => {
    axios.get.mockResolvedValueOnce({
      data: { data: [{ id: "1", title: "测试" }] },
    });

    const store = useNovelStore();
    await store.fetchNovels(true);
    expect(store.novels.length).toBe(1);

    axios.delete.mockResolvedValueOnce({});
    await store.deleteNovel("1");

    expect(axios.delete).toHaveBeenCalledWith("/novels/1");
    expect(store.novels.length).toBe(0);
  });
});
