import { describe, it, expect, beforeEach } from "vitest";
import {
  axios,
  flushTaskCenterPromises,
  mountTaskCenter,
  queueRevisionBatchTaskDetail,
  queueTaskCenterInitialLoad,
  resetTaskCenterMocks,
} from "./task-center-test-utils";

describe("GenerationTaskCenter detail panel", () => {
  beforeEach(() => {
    resetTaskCenterMocks();
  });

  it("loads metadata-only revision batch detail from task snapshots", async () => {
    queueTaskCenterInitialLoad();
    queueRevisionBatchTaskDetail();

    const wrapper = await mountTaskCenter();

    const detailButtons = wrapper
      .findAll("button")
      .filter((button) => button.text() === "查看详情");
    await detailButtons[1].trigger("click");
    await flushTaskCenterPromises();

    expect(axios.get).toHaveBeenCalledWith(
      "/generator/task-snapshots/low_score_revision_batch/rev-batch-1",
    );
    expect(wrapper.get('[data-testid="task-detail-panel"]').text()).toContain(
      "第二章",
    );
    expect(wrapper.get('[data-testid="task-detail-panel"]').text()).toContain(
      "失败",
    );
    expect(wrapper.get('[data-testid="task-detail-panel"]').text()).toContain(
      "RuntimeError: details redacted",
    );
    expect(
      wrapper.get('[data-testid="task-detail-panel"]').text(),
    ).not.toContain("正文");
  });
});
