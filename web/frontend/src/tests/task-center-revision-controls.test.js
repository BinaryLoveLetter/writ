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

describe("GenerationTaskCenter revision batch controls", () => {
  beforeEach(() => {
    resetTaskCenterMocks();
  });

  it("retries failed low-score revision batches through snapshot routes", async () => {
    queueTaskCenterInitialLoad();
    queueTaskActionSuccess();
    queueEmptyTaskCenterRefresh();

    const wrapper = await mountTaskCenter();

    await wrapper
      .findAll("button")
      .find((button) => button.text() === "重试失败项")
      .trigger("click");
    await flushTaskCenterPromises();

    expect(axios.post).toHaveBeenCalledWith(
      "/chapters/revision-batches/rev-batch-1/retry-failed",
    );
  });
});
