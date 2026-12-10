import { describe, it, expect, beforeEach } from "vitest";
import {
  axios,
  flushTaskCenterPromises,
  mountTaskCenter,
  queueEmptyTaskCenterRefresh,
  queueTaskActionSuccess,
  queueTaskCenterInitialLoad,
  resetTaskCenterMocks,
} from "./task-center-test-utils";

describe("GenerationTaskCenter checkpoint controls", () => {
  beforeEach(() => {
    resetTaskCenterMocks();
  });

  it("resumes checkpoints for tasks with saved checkpoints", async () => {
    queueTaskCenterInitialLoad();
    queueTaskActionSuccess();
    queueEmptyTaskCenterRefresh();

    const wrapper = await mountTaskCenter();

    await wrapper
      .findAll("button")
      .find((button) => button.text() === "恢复断点")
      .trigger("click");
    await flushTaskCenterPromises();

    expect(axios.post).toHaveBeenCalledWith("/generator/resume/task-1");
  });
});
