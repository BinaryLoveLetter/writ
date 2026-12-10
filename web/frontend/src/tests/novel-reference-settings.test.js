import { flushPromises, mount } from "@vue/test-utils";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import NovelEditDialog from "../components/novels/NovelEditDialog.vue";
import NovelCreateDialog from "../components/novels/NovelCreateDialog.vue";
import { defaultCreateForm } from "../utils/novelDialogs";
import { useNovelDialogs } from "../composables/useNovelDialogs";
import axios from "../utils/axios";

vi.mock("../utils/axios", () => ({ default: { post: vi.fn() } }));
vi.mock("../utils/toast", () => ({ showToast: vi.fn() }));

const wrappers = [];

describe("小说弹窗的参考设置", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    axios.post.mockResolvedValue({ data: { data: [] } });
  });
  afterEach(() => wrappers.splice(0).forEach((wrapper) => wrapper.unmount()));

  it("编辑旧小说时展示保存的参考作品并允许切换整本参考模式", async () => {
    const wrapper = mount(NovelEditDialog, {
      props: {
        modelValue: true,
        novel: {
          id: "novel-1",
          title: "旧书",
          genres: ["悬疑"],
          reference_ids: "12",
        },
        presetGenres: [],
      },
      global: { stubs: { teleport: true } },
    });
    wrappers.push(wrapper);
    await flushPromises();

    const mode = wrapper.get('[data-testid="reference-mode"]');
    expect(mode.element.value).toBe("manual");
    expect(wrapper.get('input[type="checkbox"]').element.checked).toBe(true);
    await mode.setValue("off");
    expect(wrapper.emitted("update-novel-field")).toContainEqual([
      { field: "reference_mode", value: "off" },
    ]);
  });

  it("新建小说默认自动参考，也可以直接选择不使用参考", async () => {
    const wrapper = mount(NovelCreateDialog, {
      props: {
        modelValue: true,
        createForm: defaultCreateForm(),
        presetGenres: [],
      },
      global: { stubs: { teleport: true } },
    });
    wrappers.push(wrapper);

    const mode = wrapper.get('[data-testid="reference-mode"]');
    expect(mode.element.value).toBe("auto");
    expect(axios.post).not.toHaveBeenCalled();
    await mode.setValue("off");
    expect(wrapper.emitted("update-create-field")).toContainEqual([
      { field: "reference_mode", value: "off" },
    ]);
  });

  it("旧书取消最后一个参考后仍保持手动空选，不改回自动", async () => {
    const novelStore = { updateNovel: vi.fn().mockResolvedValue(undefined) };
    const dialogs = useNovelDialogs({ novelStore, presetStore: {} });
    dialogs.editNovel({
      id: "novel-1",
      title: "旧书",
      genre: "悬疑",
      reference_ids: "uuid-ref-a",
    });
    dialogs.updateCurrentNovelField({ field: "reference_ids", value: [] });
    await dialogs.updateNovel();

    expect(novelStore.updateNovel).toHaveBeenCalledWith(
      "novel-1",
      expect.objectContaining({ reference_mode: "manual", reference_ids: [] }),
    );
  });

  it("整本参考设置保存失败时弹窗保持打开并显示可重试的错误", async () => {
    const novelStore = {
      updateNovel: vi.fn().mockRejectedValue(new Error("保存失败")),
    };
    const dialogs = useNovelDialogs({ novelStore, presetStore: {} });
    dialogs.editNovel({
      id: "novel-1",
      title: "旧书",
      genre: "悬疑",
      reference_mode: "off",
    });
    await dialogs.updateNovel();
    const wrapper = mount(NovelEditDialog, {
      props: {
        modelValue: dialogs.showEditDialog.value,
        novel: dialogs.currentNovel.value,
        presetGenres: [],
        saveError: dialogs.dialogSaveError?.value || "",
      },
      global: { stubs: { teleport: true } },
    });
    wrappers.push(wrapper);

    expect(wrapper.get('[role="alert"]').text()).toContain("更新失败");
    expect(wrapper.get('[role="dialog"]').isVisible()).toBe(true);
  });
});
