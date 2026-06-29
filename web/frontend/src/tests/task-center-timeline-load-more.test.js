import { describe, it, expect, beforeEach } from "vitest";
import { taskEventsPayload } from "./task-center-payloads";
import {
  axios,
  flushTaskCenterPromises,
  mountTaskCenter,
  queueOlderGenerationTaskEventPage,
  queueTaskCenterInitialLoad,
  resetTaskCenterMocks,
} from "./task-center-test-utils";

describe("GenerationTaskCenter task timeline pagination", () => {
  beforeEach(() => {
    resetTaskCenterMocks();
  });

  it("loads more timeline events with offset pagination", async () => {
    queueTaskCenterInitialLoad({
      eventsPayload: taskEventsPayload({
        pagination: {
          limit: 6,
          offset: 0,
          returned_count: 2,
          total_count: 3,
          has_more: true,
          next_offset: 2,
        },
      }),
    });
    queueOlderGenerationTaskEventPage();

    const wrapper = await mountTaskCenter();

    await wrapper.get('[data-testid="load-more-events"]').trigger("click");
    await flushTaskCenterPromises();

    expect(axios.get).toHaveBeenLastCalledWith(
      "/generator/task-events?novel_id=novel-1&limit=6&offset=2&time_range=all",
    );
    expect(wrapper.get(".timeline-list").text()).toContain("全书生成完成");
    expect(wrapper.text()).toContain("事件 3 / 3");
  });
});
