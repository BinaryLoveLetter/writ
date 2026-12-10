import { describe, it, expect, beforeEach } from "vitest";
import {
  axios,
  mountTaskCenterAfterInitialLoad,
  resetTaskCenterMocks,
} from "./task-center-test-utils";

describe("GenerationTaskCenter initial load", () => {
  beforeEach(() => {
    resetTaskCenterMocks();
  });

  it("loads task snapshots, checkpoints, events, and monitor summary", async () => {
    const wrapper = await mountTaskCenterAfterInitialLoad();

    expect(axios.get).toHaveBeenNthCalledWith(1, "/generator/task-snapshots");
    expect(axios.get).toHaveBeenNthCalledWith(2, "/generator/checkpoints");
    expect(axios.get).toHaveBeenNthCalledWith(
      3,
      "/generator/task-events?novel_id=novel-1&limit=6&offset=0&time_range=all",
    );
    expect(axios.get).toHaveBeenNthCalledWith(
      4,
      "/generator/task-monitor?novel_id=novel-1",
    );
    expect(wrapper.get('[data-testid="task-monitor"]').text()).toContain(
      "任务监控摘要",
    );
    expect(wrapper.get('[data-testid="task-monitor"]').text()).toContain(
      "需要处理",
    );
    expect(wrapper.get('[data-testid="task-monitor"]').text()).toContain(
      "错误事件",
    );
  });
});
