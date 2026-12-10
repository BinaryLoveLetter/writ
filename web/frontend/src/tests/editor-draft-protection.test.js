import { nextTick, ref } from "vue";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import axios from "../utils/axios";
import { useEditorStreaming } from "../composables/useEditorStreaming";
import {
  conflictError,
  createDraftEditor,
  deferred,
  savedResponse,
  VERSION_1,
} from "./editor-draft-test-utils";

vi.mock("../utils/axios", () => ({
  default: {
    defaults: { baseURL: "/api" },
    post: vi.fn(),
    get: vi.fn(),
    put: vi.fn(),
  },
}));
vi.mock("../utils/toast", () => ({ showToast: vi.fn() }));

const editors = [];
async function setup() {
  const editor = await createDraftEditor();
  editors.push(editor);
  return editor;
}

describe("编辑器候选稿不会提前修改原稿", () => {
  beforeEach(() => vi.clearAllMocks());
  afterEach(() => {
    editors.splice(0).forEach((editor) => editor.stop());
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
  });

  it("生成显式请求预览，保留原文和参考模式，不自动保存", async () => {
    const { actions, state } = await setup();

    await actions.generateChapter();

    expect(axios.post).toHaveBeenCalledWith(
      "/ai/generate-chapter",
      expect.objectContaining({
        auto_save: false,
        reference_mode: "manual",
        reference_ids: ["uuid-ref-a"],
      }),
    );
    expect(state.content.value).toBe("作者的原稿");
    expect(state.aiResult.value).toBe("AI候选稿");
    expect(axios.put).not.toHaveBeenCalled();
  });

  it("反检测改写使用现有纯预览接口及当前输入，不按章号重新读取覆盖", async () => {
    const { quality, state } = await setup();
    state.content.value = "作者刚刚手改的内容";
    axios.get.mockClear();

    await quality.aiRewriteChapter();

    expect(axios.post).toHaveBeenCalledWith("/detection/rewrite", {
      novel_id: "novel-1",
      content: "作者刚刚手改的内容",
      target_ai_prob: 0.3,
    });
    expect(state.content.value).toBe("作者刚刚手改的内容");
    expect(state.aiResult.value).toBe("改写候选稿");
    expect(axios.get).not.toHaveBeenCalled();
    expect(axios.put).not.toHaveBeenCalled();
  });

  it.each(["generateChapter", "aiRewriteChapter"])(
    "%s等待期间继续手写，迟到结果不覆盖或冒充当前候选稿",
    async (action) => {
      const { actions, quality, state } = await setup();
      const response = deferred();
      axios.post.mockReturnValueOnce(response.promise);
      const pending = (actions[action] || quality[action])();
      await vi.waitFor(() => expect(axios.post).toHaveBeenCalled());
      state.content.value = "等待时作者新增的一段";
      response.resolve({
        data: {
          data: {
            content: "旧生成结果",
            rewritten_content: "旧改写结果",
            was_rewritten: true,
          },
        },
      });
      await pending;

      expect(state.content.value).toBe("等待时作者新增的一段");
      expect(state.aiResult.value).toBe("");
    },
  );

  it("手改后恢复原文字也使之前的生成请求失效", async () => {
    const { actions, state } = await setup();
    const response = deferred();
    axios.post.mockReturnValueOnce(response.promise);
    const pending = actions.generateChapter();
    await vi.waitFor(() => expect(axios.post).toHaveBeenCalled());
    state.content.value = "临时修改";
    state.content.value = "作者的原稿";
    response.resolve({ data: { data: { content: "旧生成结果" } } });
    await pending;

    expect(state.aiResult.value).toBe("");
  });

  it.each(["generateChapter", "aiRewriteChapter"])(
    "%s等待期间切章，不向新章节回填旧结果",
    async (action) => {
      const { actions, quality, state, session } = await setup();
      const response = deferred();
      axios.post.mockReturnValueOnce(response.promise);
      const pending = (actions[action] || quality[action])();
      await vi.waitFor(() => expect(axios.post).toHaveBeenCalled());
      await session.loadChapterContent("chapter-2");
      response.resolve({
        data: {
          data: {
            content: "第一章旧生成结果",
            rewritten_content: "第一章旧改写结果",
            was_rewritten: true,
          },
        },
      });
      await pending;

      expect(state.content.value).toBe("第二章原稿");
      expect(state.aiResult.value).toBe("");
    },
  );

  it("确认替换后立即带版本安全保存，成功前不修改输入框也不清空候选", async () => {
    const { actions, state, session } = await setup();
    await actions.generateChapter();
    const response = deferred();
    axios.put.mockReturnValueOnce(response.promise);

    const applying = actions.replaceWithAIResult();
    await vi.waitFor(() => expect(axios.put).toHaveBeenCalled());
    expect(axios.put).toHaveBeenCalledWith(
      "/chapters/detail/chapter-1",
      expect.objectContaining({
        content: "AI候选稿",
        expected_content_version: VERSION_1,
      }),
    );
    expect(state.content.value).toBe("作者的原稿");
    expect(state.aiResult.value).toBe("AI候选稿");
    response.resolve(savedResponse());
    await applying;

    expect(state.content.value).toBe("AI候选稿");
    expect(state.aiResult.value).toBe("");
    expect(session.saveStatus.value).toBe("saved");
  });

  it("确认弹窗期间切章，批准旧弹窗也不能替换新章", async () => {
    const { actions, state, session, confirm } = await setup();
    await actions.generateChapter();
    const approval = deferred();
    confirm.mockReturnValueOnce(approval.promise);
    const applying = actions.replaceWithAIResult();
    await session.loadChapterContent("chapter-2");
    approval.resolve(true);
    await applying;

    expect(state.content.value).toBe("第二章原稿");
    expect(axios.put).not.toHaveBeenCalled();
  });

  it("候选生成后又手改原稿，不能直接应用已过期候选", async () => {
    const { actions, state } = await setup();
    await actions.generateChapter();
    state.content.value = "作者保留的新版本";
    await nextTick();

    await actions.replaceWithAIResult();

    expect(state.content.value).toBe("作者保留的新版本");
    expect(axios.put).not.toHaveBeenCalled();
  });

  it("确认应用遇到409，保留原输入和候选，持续显示冲突且不刷新覆盖", async () => {
    const { actions, state, session } = await setup();
    await actions.generateChapter();
    axios.get.mockClear();
    axios.put.mockRejectedValueOnce(conflictError());

    await actions.replaceWithAIResult();

    expect(state.content.value).toBe("作者的原稿");
    expect(state.aiResult.value).toBe("AI候选稿");
    expect(session.saveError.value).toContain("冲突");
    expect(axios.get).not.toHaveBeenCalled();
  });

  it.each([
    ["suggestContinuation", { suggestion: "旧续写建议" }],
    ["summarizeText", { summary: "旧总结" }],
    ["checkConsistency", { issues: "旧一致性结果", quality: { score: 1 } }],
    ["selfCheckChapter", { check_result: "旧自检", verdict: "PASS" }],
  ])("%s也不能把旧章节的异步输出留给新章节应用", async (action, data) => {
    const { actions, state, session } = await setup();
    const response = deferred();
    axios.post.mockReturnValueOnce(response.promise);
    const pending = actions[action]();
    await session.loadChapterContent("chapter-2");
    response.resolve({ data: { data } });
    await pending;

    expect(state.aiResult.value).toBe("");
    expect(state.qualityReport.value).toBeNull();
    expect(state.content.value).toBe("第二章原稿");
  });

  it("保存候选期间继续手写，成功响应不覆盖后输入的内容", async () => {
    const { actions, state, session } = await setup();
    await actions.generateChapter();
    const response = deferred();
    axios.put.mockReturnValueOnce(response.promise);
    const pending = actions.replaceWithAIResult();
    await vi.waitFor(() => expect(axios.put).toHaveBeenCalled());
    state.content.value = "确认以后作者继续输入的文本";
    response.resolve(savedResponse());
    await pending;

    expect(state.content.value).toBe("确认以后作者继续输入的文本");
    expect(session.saveStatus.value).toBe("unsaved");
    expect(session.saveMessage.value).toContain("仍有未保存");
  });

  it("保存候选失败后仍能明确重试，不丢弃原稿与候选", async () => {
    const { actions, state, session } = await setup();
    await actions.generateChapter();
    axios.put.mockRejectedValueOnce(new Error("网络暂时不可用"));

    await actions.replaceWithAIResult();

    expect(state.content.value).toBe("作者的原稿");
    expect(state.aiResult.value).toBe("AI候选稿");
    expect(session.saveError.value).toContain("请重试");
    await actions.replaceWithAIResult();
    expect(axios.put).toHaveBeenCalledTimes(2);
    expect(state.content.value).toBe("AI候选稿");
  });

  it("流式输出绑定来源章节，手写后不继续往旧候选拼接迟到片段", async () => {
    const { state, session, actions } = await setup();
    const nextChunk = deferred();
    const reader = {
      read: vi
        .fn()
        .mockResolvedValueOnce({
          done: false,
          value: new TextEncoder().encode(
            'data: {"content":"第一段","length":3}\n',
          ),
        })
        .mockReturnValueOnce(nextChunk.promise)
        .mockResolvedValue({ done: true }),
    };
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        body: { getReader: () => reader },
      }),
    );
    const streaming = useEditorStreaming({
      ...state,
      ...session,
      aiLoadingText: ref(""),
      streamProgress: ref(0),
    });
    const pending = streaming.aiContinueStream();
    await vi.waitFor(() => expect(state.aiResult.value).toBe("第一段"));
    state.content.value = "流式等待期间作者输入的新正文";
    nextChunk.resolve({
      done: false,
      value: new TextEncoder().encode(
        'data: {"content":"旧后续","length":6}\n',
      ),
    });
    await pending;

    expect(state.aiResult.value).toBe("第一段");
    expect(state.aiResultMeta.value.context.chapterId).toBe("chapter-1");
    expect(actions.aiResultStale.value).toBe(true);
    expect(state.content.value).toBe("流式等待期间作者输入的新正文");
  });
});
