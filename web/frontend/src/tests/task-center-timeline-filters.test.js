import { describe, it, expect, beforeEach } from "vitest";
import {
  axios,
  flushTaskCenterPromises,
  mountTaskCenter,
  queueEmptyTimeRangeTaskEvents,
  queueTaskCenterInitialLoad,
  resetTaskCenterMocks,
} from "./task-center-test-utils";

describe("GenerationTaskCenter task timeline filters", () => {
  beforeEach(() => {
    resetTaskCenterMocks();
  });

  it("filters task timeline events by time range", async () => {
    queueTaskCenterInitialLoad();
    queueEmptyTimeRangeTaskEvents();

    const wrapper = await mountTaskCenter();

    await wrapper
      .get('[data-testid="event-time-range-filter"]')
      .setValue("24h");
    await flushTaskCenterPromises();

    expect(axios.get).toHaveBeenLastCalledWith(
      "/generator/task-events?novel_id=novel-1&limit=6&offset=0&time_range=24h",
    );
    expect(wrapper.get('[data-testid="task-event-timeline"]').text()).toContain(
      "没有匹配事件",
    );
  });
});
