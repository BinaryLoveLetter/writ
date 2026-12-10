import { mount } from "@vue/test-utils";
import { afterEach, describe, expect, it, vi } from "vitest";
import EditorAiResultPanel from "../components/editor/EditorAiResultPanel.vue";
import EditorWorkspaceLayout from "../components/editor/EditorWorkspaceLayout.vue";

describe("参考模式选择界面", () => {
  afterEach(() => vi.restoreAllMocks());
  it("手动空选明确说明没有外部参考，并通过有标签的控件切换模式", async () => {
    const wrapper = mount(EditorAiResultPanel, {
      props: {
        showRefSelector: true,
        referenceMode: "manual",
        selectedRefIds: [],
        availableRefs: [],
      },
    });

    const mode = wrapper.get('[data-testid="reference-mode"]');
    expect(wrapper.get(`label[for="${mode.attributes("id")}"]`).text()).toBe(
      "参考模式",
    );
    expect(wrapper.text()).toContain("未选择作品，本次不会引用外部参考");
    await mode.setValue("off");
    expect(wrapper.emitted("update:reference-mode")).toEqual([["off"]]);
  });

  it("保存失败即使面板收起也持续显示，展开后可以重试保存", async () => {
    const wrapper = mount(EditorAiResultPanel, {
      props: {
        referenceMode: "off",
        referenceDirty: true,
        referenceSaveError: "参考设置保存失败，请重试；本次未开始生成",
        selectedRefIds: [12],
        availableRefs: [],
      },
    });

    expect(wrapper.get('[role="alert"]').text()).toContain("参考设置保存失败");
    await wrapper.setProps({ showRefSelector: true });
    expect(wrapper.text()).toContain("本书设定和前文记忆仍会使用");
    await wrapper
      .get('[data-testid="save-reference-settings"]')
      .trigger("click");
    expect(wrapper.emitted("save-reference-settings")).toHaveLength(1);
  });

  it("编辑器工作区把模式和保存操作完整传递到参考控件", async () => {
    const wrapper = mount(EditorWorkspaceLayout, {
      props: {
        showAIPanel: true,
        showRefSelector: true,
        referenceMode: "off",
        referenceDirty: true,
      },
      global: {
        stubs: { ChapterEditorCanvas: true, ChapterOutlinePanel: true },
      },
    });

    expect(wrapper.get('[data-testid="reference-mode"]').element.value).toBe(
      "off",
    );
    await wrapper.get('[data-testid="reference-mode"]').setValue("manual");
    await wrapper
      .get('[data-testid="save-reference-settings"]')
      .trigger("click");
    expect(wrapper.emitted("update:reference-mode")).toEqual([["manual"]]);
    expect(wrapper.emitted("save-reference-settings")).toHaveLength(1);
  });

  it("工作区将段落数作为数字传给编辑画布，不产生属性类型警告", () => {
    const warn = vi.spyOn(console, "warn").mockImplementation(() => {});
    const wrapper = mount(EditorWorkspaceLayout, { props: { paragraphs: 2 } });

    expect(
      wrapper
        .findComponent({ name: "ChapterEditorCanvas" })
        .props("paragraphs"),
    ).toBe(2);
    expect(warn.mock.calls.flat().join(" ")).not.toContain("Invalid prop");
  });
});
