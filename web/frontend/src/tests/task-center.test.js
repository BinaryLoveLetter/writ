import { describe, it, expect, beforeEach } from "vitest";
import {
  mountTaskCenterAfterInitialLoad,
  resetTaskCenterMocks,
} from "./task-center-test-utils";

describe("GenerationTaskCenter generation task card", () => {
  beforeEach(() => {
    resetTaskCenterMocks();
  });

  it("renders filtered generation task snapshots and failed chapters", async () => {
    const wrapper = await mountTaskCenterAfterInitialLoad();

    expect(wrapper.text()).toContain("生成");
    expect(wrapper.text()).toContain("任务 task-1");
    expect(wrapper.text()).toContain("已暂停");
    expect(wrapper.text()).toContain("50.0%");
    expect(wrapper.text()).toContain("#4");
    expect(wrapper.get('[data-testid="task-stale-badge"]').text()).toContain(
      "心跳超时",
    );
    expect(
      wrapper.get('[data-testid="task-persisted-badge"]').text(),
    ).toContain("已落库");
    expect(
      wrapper.get('[data-testid="task-recovered-badge"]').text(),
    ).toContain("重启恢复");
    expect(wrapper.get('[data-testid="task-recovery-hint"]').text()).toContain(
      "断点恢复",
    );
  });
});
