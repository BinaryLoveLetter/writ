import { describe, it, expect, beforeEach } from "vitest";
import {
  axios,
  mountProductWorkspaceAfterLoad,
  resetProductWorkspaceMocks,
} from "./product-workspace-test-utils";

describe("ProductWorkspace", () => {
  beforeEach(() => {
    resetProductWorkspaceMocks();
  });

  it("loads workspace task, checkpoint, and readiness summaries", async () => {
    const wrapper = await mountProductWorkspaceAfterLoad({
      novels: [
        {
          id: "novel-1",
          title: "测试小说",
          genre: "玄幻",
          chapter_count: 3,
          total_words: 12000,
        },
      ],
    });

    expect(axios.get).toHaveBeenNthCalledWith(1, "/generator/task-snapshots", {
      silent: true,
    });
    expect(axios.get).toHaveBeenNthCalledWith(2, "/generator/checkpoints", {
      silent: true,
    });
    expect(axios.get).toHaveBeenNthCalledWith(
      3,
      "/generator/operations-summary?novel_id=novel-1",
      { silent: true },
    );
    expect(axios.get).toHaveBeenNthCalledWith(
      5,
      "/novels/novel-1/publish-readiness",
      { silent: true },
    );
    expect(wrapper.get('[data-testid="workspace-readiness"]').text()).toContain(
      "76",
    );
    expect(
      wrapper.get('[data-testid="workspace-operations-summary"]').text(),
    ).toContain("需要处理");
    expect(
      wrapper.get('[data-testid="workspace-operations-summary"]').text(),
    ).toContain("异常");
    expect(
      wrapper.get('[data-testid="workspace-operations-summary"]').text(),
    ).toContain("阻断");
    expect(
      wrapper.get('[data-testid="workspace-operations-summary"]').text(),
    ).toContain("降级");
    expect(
      wrapper.get('[data-testid="workspace-operations-summary"]').text(),
    ).toContain("阻断");
    expect(
      wrapper.get('[data-testid="workspace-operations-summary"]').text(),
    ).toContain("已存");
    expect(
      wrapper.get('[data-testid="workspace-operations-summary"]').text(),
    ).toContain("Shadow");
    expect(
      wrapper.get('[data-testid="workspace-operations-summary"]').text(),
    ).toContain("4");
    expect(
      wrapper.get('[data-testid="workspace-operation-actions"]').text(),
    ).toContain("叙事上下文");
    expect(
      wrapper.get('[data-testid="workspace-operation-actions"]').text(),
    ).toContain("处理任务");
    expect(
      wrapper.get('[data-testid="workspace-operation-actions"]').text(),
    ).toContain("查看发布");
    expect(
      wrapper.get('[data-testid="workspace-operation-actions"]').text(),
    ).toContain("修复语义检索");
    expect(wrapper.text()).toContain("1.2 万字");
    expect(wrapper.text()).toContain("恢复断点");
    expect(wrapper.text()).toContain("异常");
  });
});
