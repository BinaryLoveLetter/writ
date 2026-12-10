import { describe, it, expect, beforeEach } from "vitest";
import {
  generationTaskSnapshotPayload,
  monitorPayload,
} from "./task-center-payloads";
import {
  axios,
  flushTaskCenterPromises,
  mountTaskCenter,
  queueTaskActionSuccess,
  queueTaskCenterRefresh,
  queueTaskCenterInitialLoad,
  resetTaskCenterMocks,
} from "./task-center-test-utils";

describe("GenerationTaskCenter task controls", () => {
  beforeEach(() => {
    resetTaskCenterMocks();
  });

  it("continues paused tasks and refreshes snapshots", async () => {
    queueTaskCenterInitialLoad();
    queueTaskActionSuccess();
    queueTaskCenterRefresh({
      snapshotsPayload: {
        items: [
          generationTaskSnapshotPayload({
            status: "running",
            progress_percent: 55,
            summary: {
              total_chapters: 6,
              completed_chapters: 3,
              failed_chapters: 0,
              failed_chapter_numbers: [],
            },
          }),
        ],
      },
      checkpointsPayload: [],
      eventsPayload: { events: [] },
      monitorPayload: monitorPayload({
        health: {
          level: "active",
          label: "运行中",
          message: "1 个后台任务正在运行",
        },
      }),
    });

    const wrapper = await mountTaskCenter();

    await wrapper
      .findAll("button")
      .find((button) => button.text() === "继续")
      .trigger("click");
    await flushTaskCenterPromises();

    expect(axios.post).toHaveBeenCalledWith("/generator/continue/task-1");
    expect(wrapper.emitted("task-changed")).toBeTruthy();
    expect(wrapper.text()).toContain("运行中");
  });
});
