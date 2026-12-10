import { describe, it, expect, beforeEach } from "vitest";
import {
  mountTaskCenterAfterInitialLoad,
  resetTaskCenterMocks,
} from "./task-center-test-utils";

describe("GenerationTaskCenter rendering summary", () => {
  beforeEach(() => {
    resetTaskCenterMocks();
  });

  it("renders diagnostics, timeline events, and checkpoint summary", async () => {
    const wrapper = await mountTaskCenterAfterInitialLoad();

    expect(wrapper.get('[data-testid="task-diagnostics"]').text()).toContain(
      "事件 2",
    );
    expect(wrapper.get('[data-testid="task-event-timeline"]').text()).toContain(
      "任务事件时间线",
    );
    expect(wrapper.get('[data-testid="task-event-timeline"]').text()).toContain(
      "章节失败",
    );
    expect(wrapper.get('[data-testid="task-event-timeline"]').text()).toContain(
      "章节修订失败",
    );
    expect(wrapper.text()).toContain("断点 3/6 章");
  });
});
