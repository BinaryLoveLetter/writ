import { nextTick } from "vue";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import axios from "../utils/axios";
import {
  conflictError,
  createDraftEditor,
  deferred,
  savedResponse,
  VERSION_1,
  VERSION_2,
  VERSION_3,
} from "./editor-draft-test-utils";

vi.mock("../utils/axios", () => ({
  default: { post: vi.fn(), get: vi.fn(), put: vi.fn() },
}));
vi.mock("../utils/toast", () => ({ showToast: vi.fn() }));

const editors = [];
async function setup(options) {
  const editor = await createDraftEditor(options);
  editors.push(editor);
  return editor;
}

describe("编辑器正文保存的版本保护", () => {
  beforeEach(() => vi.clearAllMocks());
  afterEach(() => {
    editors.splice(0).forEach((editor) => editor.stop());
    vi.restoreAllMocks();
  });

  it("普通保存发送加载版本，后续保存使用最近一次成功响应的版本", async () => {
    const { session, state, chapterStore } = await setup();
    state.content.value = "第一次手改";
    await session.saveContent();
    expect(axios.put).toHaveBeenNthCalledWith(
      1,
      "/chapters/detail/chapter-1",
      expect.objectContaining({ expected_content_version: VERSION_1 }),
    );
    expect(chapterStore.currentChapter.content_version).toBe(VERSION_2);

    state.content.value = "第二次手改";
    await session.saveContent();
    expect(axios.put).toHaveBeenNthCalledWith(
      2,
      "/chapters/detail/chapter-1",
      expect.objectContaining({ expected_content_version: VERSION_2 }),
    );
  });

  it("保存串行执行，前一次成功后才以新版本发送后一次输入", async () => {
    const { session, state } = await setup();
    const first = deferred();
    axios.put.mockReturnValueOnce(first.promise);
    state.content.value = "先保存的文本";
    const savingFirst = session.saveContent();
    await vi.waitFor(() => expect(axios.put).toHaveBeenCalledTimes(1));
    state.content.value = "随后又输入的文本";
    const savingSecond = session.saveContent();
    await nextTick();
    expect(axios.put).toHaveBeenCalledTimes(1);

    first.resolve(savedResponse(VERSION_2));
    await Promise.all([savingFirst, savingSecond]);
    expect(axios.put).toHaveBeenNthCalledWith(
      2,
      "/chapters/detail/chapter-1",
      expect.objectContaining({
        content: "随后又输入的文本",
        expected_content_version: VERSION_2,
      }),
    );
    expect(state.content.value).toBe("随后又输入的文本");
  });

  it("保存期间又编辑，返回成功不能把新输入误标为已保存", async () => {
    const { session, state, chapterStore } = await setup();
    const response = deferred();
    axios.put.mockReturnValueOnce(response.promise);
    state.content.value = "请求实际保存的文本";
    const saving = session.saveContent();
    await vi.waitFor(() => expect(axios.put).toHaveBeenCalled());
    state.content.value = "尚未保存的更新输入";
    await nextTick();
    response.resolve(savedResponse());
    await saving;

    expect(state.content.value).toBe("尚未保存的更新输入");
    expect(session.saveStatus.value).toBe("unsaved");
    expect(chapterStore.currentChapter.content).toBe("请求实际保存的文本");
  });

  it("409不采纳服务端新token、不自动重试，也不丢弃本地输入", async () => {
    const { session, state } = await setup();
    state.content.value = "发生冲突时的本地输入";
    axios.put.mockRejectedValueOnce(conflictError());
    axios.get.mockClear();

    expect(await session.saveContent()).toBe(false);
    expect(state.content.value).toBe("发生冲突时的本地输入");
    expect(session.saveError.value).toContain("冲突");
    expect(session.contentVersion.value).toBe(VERSION_1);
    expect(session.contentVersion.value).not.toBe(VERSION_3);
    expect(session.saveStatus.value).toBe("unsaved");
    expect(axios.put).toHaveBeenCalledTimes(1);
    expect(axios.get).not.toHaveBeenCalled();
  });

  it("版本缺失时不发送无条件覆盖请求", async () => {
    const { session, state } = await setup({ version: "" });
    state.content.value = "不能无版本保存的输入";

    expect(await session.saveContent()).toBe(false);
    expect(axios.put).not.toHaveBeenCalled();
    expect(session.saveError.value).toContain("版本");
  });

  it("重新载入章节列表期间不借用旧版本保存当前缓冲区", async () => {
    const { session, state, chapters } = await setup();
    const response = deferred();
    state.content.value = "重新载入前的本地输入";
    axios.get.mockReturnValueOnce(response.promise);
    const reloading = session.loadEditorData();
    const loadingVersion = session.contentVersion.value;
    const saved = await session.saveContent();
    response.resolve({ data: { data: Object.values(chapters) } });
    await reloading;

    expect(loadingVersion).toBe("");
    expect(saved).toBe(false);
    expect(axios.put).not.toHaveBeenCalled();
  });

  it("加载中捕获的保存不能在排队后借用新版本提交旧输入", async () => {
    const { session, state, chapters } = await setup();
    const response = deferred();
    const detailResponse = deferred();
    axios.put.mockReturnValueOnce(response.promise);
    state.content.value = "加载前排队的本地输入";
    const firstSave = session.saveContent();
    await vi.waitFor(() => expect(axios.put).toHaveBeenCalledTimes(1));
    axios.get.mockReturnValueOnce(detailResponse.promise);
    const reloading = session.loadChapterContent("chapter-1");
    const queuedSave = session.saveContent();
    detailResponse.resolve({
      data: {
        data: {
          ...chapters["chapter-1"],
          content: "重新载入的服务器正文",
          content_version: VERSION_3,
        },
      },
    });
    await reloading;
    response.resolve(savedResponse());
    const [, savedQueued] = await Promise.all([firstSave, queuedSave]);

    expect(savedQueued).toBe(false);
    expect(axios.put).toHaveBeenCalledTimes(1);
    expect(state.content.value).toBe("重新载入的服务器正文");
    expect(session.contentVersion.value).toBe(VERSION_3);
  });

  it("同章已重新载入更新版本时，迟到的保存响应不回退Pinia缓存", async () => {
    const { session, state, chapters, chapterStore } = await setup();
    const response = deferred();
    axios.put.mockReturnValueOnce(response.promise);
    state.content.value = "先前请求保存的正文";
    const saving = session.saveContent();
    await vi.waitFor(() => expect(axios.put).toHaveBeenCalledTimes(1));
    chapters["chapter-1"] = {
      ...chapters["chapter-1"],
      content: "其他页面保存后的新正文",
      content_version: VERSION_3,
    };
    await session.loadEditorData();
    response.resolve(savedResponse());
    await saving;

    expect(session.contentVersion.value).toBe(VERSION_3);
    expect(chapterStore.currentChapter.content_version).toBe(VERSION_3);
    expect(chapterStore.currentChapter.content).toBe("其他页面保存后的新正文");
    expect(
      chapterStore.chapters.find((chapter) => chapter.id === "chapter-1")
        .content_version,
    ).toBe(VERSION_3);
  });

  it("保存缓存使用请求发出时的字段快照，不读之后被修改的参数对象", async () => {
    const { chapterStore } = await setup();
    const response = deferred();
    axios.put.mockReturnValueOnce(response.promise);
    const request = {
      content: "实际发出的请求正文",
      expected_content_version: VERSION_1,
    };
    const saving = chapterStore.updateChapter("chapter-1", request);
    request.content = "之后改动参数对象的内容";
    response.resolve(savedResponse());
    await saving;

    expect(chapterStore.currentChapter.content).toBe("实际发出的请求正文");
  });

  it("保存返回时已换章，不污染当前章节标题、版本或保存状态", async () => {
    const { session, state } = await setup();
    const response = deferred();
    axios.put.mockReturnValueOnce(response.promise);
    state.content.value = "第一章保存中的内容";
    const saving = session.saveContent();
    await vi.waitFor(() => expect(axios.put).toHaveBeenCalled());
    await session.loadChapterContent("chapter-2");
    state.content.value = "第二章新的未保存输入";
    await nextTick();
    response.resolve(savedResponse());
    await saving;

    expect(state.content.value).toBe("第二章新的未保存输入");
    expect(session.currentChapterId.value).toBe("chapter-2");
    expect(session.contentVersion.value).toBe(VERSION_3);
    expect(session.saveStatus.value).toBe("unsaved");
  });

  it("正文与快照已提交但辅助报告失败，仍记录成功及新版本并提示警告", async () => {
    const { session, state } = await setup();
    state.content.value = "已保存的正文";
    const response = savedResponse();
    response.data.data.post_save_warning = "辅助契约报告暂未更新，请稍后重试";
    axios.put.mockResolvedValueOnce(response);

    expect(await session.saveContent()).toBe(true);
    expect(session.contentVersion.value).toBe(VERSION_2);
    expect(session.saveStatus.value).toBe("saved");
    expect(session.saveError.value).toBe("");
    expect(session.saveWarning.value).toContain("辅助契约报告");
  });

  it("显式新建空章节后使用新章节的版本令牌保存首次正文", async () => {
    const { session, state, chapters } = await setup();
    chapters["chapter-3"] = {
      id: "chapter-3",
      novel_id: "novel-1",
      chapter_number: 3,
      title: "第3章",
      content: "",
      content_version: VERSION_3,
    };
    axios.post.mockResolvedValueOnce({
      data: { data: { chapter_id: "chapter-3", content_version: VERSION_3 } },
    });

    await session.createNewChapter();
    expect(axios.post).toHaveBeenCalledWith(
      "/chapters/",
      expect.objectContaining({ content: "" }),
    );
    expect(session.currentChapterId.value).toBe("chapter-3");
    expect(session.contentVersion.value).toBe(VERSION_3);
    state.content.value = "新章节首段正文";
    await session.saveContent();
    expect(axios.put).toHaveBeenCalledWith(
      "/chapters/detail/chapter-3",
      expect.objectContaining({ expected_content_version: VERSION_3 }),
    );
  });
});
