import { effectScope, nextTick, reactive, ref } from "vue";
import { createPinia, setActivePinia } from "pinia";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { useEditorReferences } from "../composables/useEditorReferences";
import { useEditorAiActions } from "../composables/useEditorAiActions";
import { useNovelStore } from "../stores/novel";
import axios from "../utils/axios";

vi.mock("../utils/axios", () => ({
  default: { post: vi.fn(), get: vi.fn(), put: vi.fn() },
}));
vi.mock("../utils/toast", () => ({ showToast: vi.fn() }));

const scopes = [];

function createEditorReferences(novel) {
  const novelStore = reactive({
    currentNovel: novel,
    updateNovel: vi.fn().mockResolvedValue(undefined),
  });
  const scope = effectScope();
  scopes.push(scope);
  return {
    novelStore,
    references: scope.run(() => useEditorReferences(novelStore)),
  };
}

function createChapterActions(novelStore, references, overrides = {}) {
  return useEditorAiActions({
    novelId: ref(novelStore.currentNovel.id),
    currentChapterId: ref("chapter-1"),
    currentChapter: ref({ chapter_number: 1 }),
    chapterTitle: ref("第一章"),
    chapterList: ref([]),
    content: ref(""),
    outlineText: ref("新的旅途"),
    ...references,
    aiResult: ref(""),
    aiLoading: ref(false),
    qualityReport: ref(null),
    directorInput: ref(""),
    directorType: ref(""),
    directorResult: ref(null),
    novelStore,
    presetStore: { fetchWorldSettings: vi.fn().mockResolvedValue({}) },
    confirm: vi.fn(),
    ...overrides,
  });
}

describe("编辑器的整本参考设置", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    axios.post.mockResolvedValue({ data: { data: [] } });
    axios.get.mockResolvedValue({ data: { data: [] } });
    axios.put.mockResolvedValue({ data: { success: true } });
  });

  afterEach(() => {
    scopes.splice(0).forEach((scope) => scope.stop());
    vi.restoreAllMocks();
  });

  it("重载旧小说时恢复已选作品，并将缺失的模式解释为手动", () => {
    const { references } = createEditorReferences({
      id: "novel-1",
      genre: "悬疑",
      reference_ids: "uuid-ref-a, book-b,uuid-ref-a",
    });

    expect(references.selectedRefIds.value).toEqual(["uuid-ref-a", "book-b"]);
    expect(references.referenceMode.value).toBe("manual");
    expect(references.referenceDirty.value).toBe(false);
  });

  it("关闭后保存整本书设置，保留已选作品以便以后恢复", async () => {
    const { novelStore, references } = createEditorReferences({
      id: "novel-1",
      reference_mode: "manual",
      reference_ids: "12,24",
    });
    references.referenceMode.value = "off";

    expect(references.referenceDirty.value).toBe(true);
    expect(await references.saveReferenceSettings()).toBe(true);
    expect(novelStore.updateNovel).toHaveBeenCalledWith("novel-1", {
      reference_mode: "off",
      reference_ids: ["12", "24"],
    });
    expect(novelStore.currentNovel.reference_mode).toBe("off");
    expect(references.referenceDirty.value).toBe(false);
    expect(references.referenceSaving.value).toBe(false);
  });

  it("切换小说后不让上一本的迟到保存覆盖新书参考设置", async () => {
    const { novelStore, references } = createEditorReferences({
      id: "novel-1",
      reference_ids: [12],
    });
    let resolveSave;
    novelStore.updateNovel.mockImplementationOnce(
      () =>
        new Promise((resolve) => {
          resolveSave = resolve;
        }),
    );
    references.referenceMode.value = "off";
    const saving = references.saveReferenceSettings();
    novelStore.currentNovel = { id: "novel-2", reference_ids: [] };
    await nextTick();
    resolveSave();

    expect(await saving).toBe(false);
    expect(references.referenceMode.value).toBe("auto");
    expect(references.selectedRefIds.value).toEqual([]);
    expect(references.referenceDirty.value).toBe(false);
    expect(references.referenceSaving.value).toBe(false);
    expect(novelStore.currentNovel.reference_mode).toBeUndefined();
  });

  it("关闭模式的章节请求明确发送off，不发送保留的手动参考", async () => {
    const { novelStore, references } = createEditorReferences({
      id: "novel-1",
      reference_mode: "off",
      reference_ids: [12],
    });
    await createChapterActions(novelStore, references).generateChapter();

    expect(axios.post).toHaveBeenCalledWith(
      "/ai/generate-chapter",
      expect.objectContaining({ reference_mode: "off", reference_ids: [] }),
    );
    expect(references.selectedRefIds.value).toEqual(["12"]);
  });

  it("未保存的参考设置先保存，保存失败时显示错误并停止生成", async () => {
    vi.spyOn(console, "error").mockImplementation(() => {});
    const { novelStore, references } = createEditorReferences({
      id: "novel-1",
    });
    references.referenceMode.value = "off";
    novelStore.updateNovel.mockRejectedValueOnce(new Error("保存服务不可用"));

    await createChapterActions(novelStore, references).generateChapter();

    expect(axios.post).not.toHaveBeenCalled();
    expect(references.referenceSaveError.value).toContain("参考设置保存失败");
    expect(references.referenceDirty.value).toBe(true);
    expect(novelStore.currentNovel.reference_mode).toBeUndefined();
  });

  it("非手动模式不为编辑器请求候选参考作品", async () => {
    const { references } = createEditorReferences({
      id: "novel-1",
      reference_mode: "off",
    });
    await references.loadAvailableRefs();
    references.referenceMode.value = "auto";
    await references.loadAvailableRefs();

    expect(axios.post).not.toHaveBeenCalled();
    expect(references.availableRefs.value).toEqual([]);
  });

  it("切换小说后丢弃上一本迟到的参考搜索结果", async () => {
    const { novelStore, references } = createEditorReferences({
      id: "novel-1",
      reference_mode: "manual",
    });
    let resolveSearch;
    axios.post.mockImplementationOnce(
      () =>
        new Promise((resolve) => {
          resolveSearch = resolve;
        }),
    );
    const firstSearch = references.loadAvailableRefs();
    novelStore.currentNovel = { id: "novel-2", reference_mode: "manual" };
    const currentReference = {
      id: 24,
      title: "当前小说参考",
      style_notes: '{"rhythm":"舒缓"}',
    };
    axios.post.mockResolvedValueOnce({ data: { data: [currentReference] } });
    await references.loadAvailableRefs();
    resolveSearch({
      data: {
        data: [
          { id: 12, title: "旧小说参考", style_notes: '{"rhythm":"急促"}' },
        ],
      },
    });
    await firstSearch;

    expect(references.availableRefs.value).toEqual([currentReference]);
    expect(references.selectedRefIds.value).toEqual([]);
  });

  it.each([
    ["auto", ["uuid-ref-a"], []],
    ["manual", ["uuid-ref-a", "book-b"], ["uuid-ref-a", "book-b"]],
    ["manual", [], []],
  ])(
    "章节请求遵守%s模式，不补选也不使用隐藏的手动选择",
    async (mode, ids, sentIds) => {
      const { novelStore, references } = createEditorReferences({
        id: "novel-1",
        reference_mode: mode,
        reference_ids: ids,
      });
      await createChapterActions(novelStore, references).generateChapter();
      expect(axios.post).toHaveBeenCalledWith(
        "/ai/generate-chapter",
        expect.objectContaining({
          reference_mode: mode,
          reference_ids: sentIds,
        }),
      );
    },
  );

  it("真实小说store更新缓存后，保存成功仍继续生成，不误认为已经换书", async () => {
    setActivePinia(createPinia());
    const novelStore = useNovelStore();
    novelStore.currentNovel = {
      id: "novel-1",
      reference_mode: "auto",
      reference_ids: ["uuid-ref-a"],
    };
    const scope = effectScope();
    scopes.push(scope);
    const references = scope.run(() => useEditorReferences(novelStore));
    references.referenceMode.value = "off";

    await createChapterActions(novelStore, references).generateChapter();

    expect(axios.put).toHaveBeenCalledWith("/novels/novel-1", {
      reference_mode: "off",
      reference_ids: ["uuid-ref-a"],
    });
    expect(axios.post).toHaveBeenCalledWith(
      "/ai/generate-chapter",
      expect.objectContaining({ reference_mode: "off", reference_ids: [] }),
    );
    expect(references.referenceSaveError.value).toBe("");
    expect(references.referenceDirty.value).toBe(false);
  });

  it("切书期间不能把当前书的参考设置用来生成上一本小说", async () => {
    const { novelStore, references } = createEditorReferences({
      id: "novel-1",
      reference_ids: ["uuid-ref-a"],
    });
    const actions = createChapterActions(novelStore, references);
    novelStore.currentNovel = { id: "novel-2", reference_mode: "off" };

    await actions.generateChapter();

    expect(axios.post).not.toHaveBeenCalled();
    expect(novelStore.updateNovel).not.toHaveBeenCalled();
  });

  it("等待预设时修改参考模式，不会把尚未保存的新模式混入当前生成", async () => {
    const { novelStore, references } = createEditorReferences({
      id: "novel-1",
      reference_mode: "auto",
    });
    let resolvePreset;
    const fetchWorldSettings = vi.fn(
      () =>
        new Promise((resolve) => {
          resolvePreset = resolve;
        }),
    );
    const generating = createChapterActions(novelStore, references, {
      presetStore: { fetchWorldSettings },
    }).generateChapter();
    await vi.waitFor(() => expect(fetchWorldSettings).toHaveBeenCalled());
    references.referenceMode.value = "off";
    resolvePreset({});
    await generating;

    expect(axios.post).toHaveBeenCalledWith(
      "/ai/generate-chapter",
      expect.objectContaining({ reference_mode: "auto", reference_ids: [] }),
    );
    expect(references.referenceDirty.value).toBe(true);
  });

  it("点击保存后立即生成会等待同一次保存，不重复提交设置", async () => {
    const { novelStore, references } = createEditorReferences({
      id: "novel-1",
      reference_mode: "auto",
    });
    references.referenceMode.value = "off";
    let resolveSave;
    novelStore.updateNovel.mockImplementationOnce(
      () =>
        new Promise((resolve) => {
          resolveSave = resolve;
        }),
    );
    const saving = references.saveReferenceSettings();
    const generating = createChapterActions(
      novelStore,
      references,
    ).generateChapter();
    resolveSave();
    await Promise.all([saving, generating]);

    expect(novelStore.updateNovel).toHaveBeenCalledTimes(1);
    expect(axios.post).toHaveBeenCalledWith(
      "/ai/generate-chapter",
      expect.objectContaining({ reference_mode: "off" }),
    );
  });
});

it("允许选择尚未完成深度分析的参考作品", async () => {
  const { references } = createEditorReferences({
    id: "novel-1",
    reference_mode: "manual",
  });
  axios.post.mockResolvedValueOnce({
    data: {
      data: [
        {
          id: 77,
          title: "待分析参考",
          analysis_status: "pending",
          style_notes: "",
        },
      ],
    },
  });

  await references.loadAvailableRefs();

  expect(references.availableRefs.value).toEqual([
    {
      id: 77,
      title: "待分析参考",
      analysis_status: "pending",
      style_notes: "",
    },
  ]);
});
