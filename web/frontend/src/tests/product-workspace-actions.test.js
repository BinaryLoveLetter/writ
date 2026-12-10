import { describe, it, expect, beforeEach } from "vitest";
import {
  mountProductWorkspaceAfterLoad,
  resetProductWorkspaceMocks,
} from "./product-workspace-test-utils";

describe("ProductWorkspace actions", () => {
  beforeEach(() => {
    resetProductWorkspaceMocks();
  });

  it("emits workspace actions with the selected novel id", async () => {
    const wrapper = await mountProductWorkspaceAfterLoad({
      novels: [{ id: "novel-1", title: "测试小说", genre: "玄幻" }],
    });

    await wrapper.get('[data-testid="workspace-open-novel"]').trigger("click");
    await wrapper.get('[data-testid="workspace-open-editor"]').trigger("click");
    await wrapper
      .get('[data-testid="workspace-start-generation"]')
      .trigger("click");

    expect(wrapper.emitted("open-novel")).toEqual([["novel-1"]]);
    expect(wrapper.emitted("open-editor")).toEqual([["novel-1"]]);
    expect(wrapper.emitted("start-generation")).toEqual([["novel-1"]]);
  });
});
