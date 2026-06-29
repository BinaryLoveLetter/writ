import { describe, expect, it } from "vitest";
import {
  getStoreAxios,
  queueStoreDeleteResponse,
  queueStorePostResponse,
  setupPiniaStoreTest,
} from "./store-test-utils";
import { useChapterStore } from "../stores/chapter";

describe("Chapter Store mutations", () => {
  setupPiniaStoreTest();

  it("creates chapters without changing request contracts", async () => {
    const store = useChapterStore();
    const axios = getStoreAxios();

    queueStorePostResponse({ success: true, data: { id: "chapter-1" } });
    await expect(
      store.createChapter({ novel_id: "novel-1", title: "第一章" }),
    ).resolves.toEqual({ success: true, data: { id: "chapter-1" } });

    expect(axios.post).toHaveBeenCalledWith("/chapters/", {
      novel_id: "novel-1",
      title: "第一章",
    });
  });

  it("updates current chapter state", async () => {
    const store = useChapterStore();
    const axios = getStoreAxios();

    store.currentChapter = { id: "chapter-1", title: "旧标题" };
    axios.put.mockResolvedValueOnce({ data: { success: true } });
    await store.updateChapter("chapter-1", { title: "新标题" });

    expect(axios.put).toHaveBeenCalledWith("/chapters/detail/chapter-1", {
      title: "新标题",
    });
    expect(store.currentChapter).toEqual({ id: "chapter-1", title: "新标题" });
  });

  it("deletes chapters and clears current chapter", async () => {
    const store = useChapterStore();
    const axios = getStoreAxios();

    store.currentChapter = { id: "chapter-1", title: "新标题" };
    store.chapters = [{ id: "chapter-1", title: "新标题" }];
    queueStoreDeleteResponse();
    await store.deleteChapter("chapter-1");

    expect(axios.delete).toHaveBeenCalledWith("/chapters/chapter-1");
    expect(store.chapters).toEqual([]);
    expect(store.currentChapter).toBeNull();
  });
});
