import { describe, it, expect, beforeEach } from "vitest";
import {
  axios,
  flushTaskCenterPromises,
  mountTaskCenter,
  queueFilteredRevisionTaskEvents,
  queueTaskCenterInitialLoad,
  resetTaskCenterMocks,
} from "./task-center-test-utils";

describe("GenerationTaskCenter task timeline", () => {
  beforeEach(() => {
    resetTaskCenterMocks();
  });

  it("filters task timeline events through query params", async () => {
    queueTaskCenterInitialLoad();
    queueFilteredRevisionTaskEvents();

    const wrapper = await mountTaskCenter();

    await wrapper
      .get('[data-testid="event-task-type-filter"]')
      .setValue("low_score_revision_batch");
    await flushTaskCenterPromises();

    expect(axios.get).toHaveBeenLastCalledWith(
      "/generator/task-events?novel_id=novel-1&limit=6&offset=0&task_type=low_score_revision_batch&time_range=all",
    );
    expect(wrapper.get(".timeline-list").text()).toContain("章节修订失败");
    expect(wrapper.get(".timeline-list").text()).not.toContain(
      "章节失败，等待断点恢复",
    );
  });
});
