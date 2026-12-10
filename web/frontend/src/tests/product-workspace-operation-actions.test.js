import { describe, it, expect, beforeEach } from "vitest";
import {
  mountProductWorkspaceAfterLoad,
  resetProductWorkspaceMocks,
} from "./product-workspace-test-utils";

describe("ProductWorkspace operation actions", () => {
  beforeEach(() => {
    resetProductWorkspaceMocks();
  });

  it("emits targeted operation actions from the workspace summary", async () => {
    const wrapper = await mountProductWorkspaceAfterLoad({
      novels: [{ id: "novel-1", title: "测试小说", genre: "玄幻" }],
    });

    const buttons = wrapper.findAll(".operation-action");
    expect(buttons).toHaveLength(4);
    await buttons[0].trigger("click");
    await buttons[1].trigger("click");
    await buttons[2].trigger("click");
    await buttons[3].trigger("click");

    expect(wrapper.emitted("open-tasks")).toEqual([["novel-1"]]);
    expect(wrapper.emitted("open-readiness")).toEqual([["novel-1"]]);
    expect(wrapper.emitted("open-references")).toEqual([["novel-1"]]);
    expect(wrapper.emitted("open-narrative")).toEqual([["novel-1"]]);
  });
});
