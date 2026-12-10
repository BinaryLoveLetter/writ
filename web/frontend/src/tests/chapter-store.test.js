import { describe, expect, it } from "vitest";
import {
  getStoreAxios,
  queueStoreGetResponse,
  setupPiniaStoreTest,
} from "./store-test-utils";
import { useChapterStore } from "../stores/chapter";

describe("Chapter Store", () => {
  setupPiniaStoreTest();

  it("fetches chapters by novel id", async () => {
    const chapters = [
      { id: "chapter-1", novel_id: "novel-1", title: "第一章" },
      { id: "chapter-2", novel_id: "novel-1", title: "第二章" },
    ];
    queueStoreGetResponse(chapters);

    const store = useChapterStore();
    const result = await store.fetchChapters("novel-1");

    const axios = getStoreAxios();
    expect(axios.get).toHaveBeenCalledWith("/chapters/", {
      params: { novel_id: "novel-1" },
    });
    expect(store.chapters).toEqual(chapters);
    expect(result).toEqual(chapters);
    expect(store.chaptersByNovelId("novel-1")).toEqual(chapters);
    expect(store.loading).toBe(false);
  });

  it("fetches chapters from flat responses", async () => {
    const chapters = [
      { id: "chapter-1", novel_id: "novel-1", title: "第一章" },
    ];
    const axios = getStoreAxios();
    axios.get.mockResolvedValueOnce({ data: chapters });

    const store = useChapterStore();
    const result = await store.fetchChapters("novel-1");

    expect(store.chapters).toEqual(chapters);
    expect(result).toEqual(chapters);
  });

  it("fetches chapter detail and exposes current id", async () => {
    const chapter = { id: "chapter-1", title: "第一章", content: "正文" };
    queueStoreGetResponse(chapter);

    const store = useChapterStore();
    const result = await store.fetchChapterDetail("chapter-1");

    const axios = getStoreAxios();
    expect(axios.get).toHaveBeenCalledWith("/chapters/detail/chapter-1");
    expect(store.currentChapter).toEqual(chapter);
    expect(store.currentChapterId).toBe("chapter-1");
    expect(result).toEqual(chapter);
  });
});
