import axios from "../utils/axios";
import {
  checkpointsPayload,
  monitorPayload,
  revisionBatchTaskDetailPayload,
  taskEventsPayload,
  taskSnapshotsPayload,
} from "./task-center-payloads";

export {
  checkpointsPayload,
  generationTaskSnapshotPayload,
  generationTaskEventPayload,
  monitorAttentionItemPayload,
  monitorPayload,
  revisionBatchSnapshotPayload,
  revisionBatchTaskDetailPayload,
  revisionTaskEventPayload,
  taskEventsPayload,
  taskSnapshotsPayload,
} from "./task-center-payloads";

export function mockInitialLoad(options = {}) {
  const initialEvents = options.eventsPayload || taskEventsPayload();
  const snapshots = options.snapshotsPayload || taskSnapshotsPayload();
  const checkpoints = options.checkpointsPayload || checkpointsPayload();
  const monitor = options.monitorPayload || monitorPayload();

  axios.get
    .mockResolvedValueOnce({
      data: {
        data: snapshots,
      },
    })
    .mockResolvedValueOnce({
      data: {
        data: checkpoints,
      },
    })
    .mockResolvedValueOnce({
      data: {
        data: initialEvents,
      },
    })
    .mockResolvedValueOnce({
      data: {
        data: monitor,
      },
    });
}

export function mockTaskActionSuccess() {
  axios.post.mockResolvedValueOnce({ data: { success: true } });
}

export function mockTaskCenterRefresh(options = {}) {
  mockInitialLoad(options);
}

export function mockEmptyTaskCenterRefresh() {
  mockTaskCenterRefresh({
    snapshotsPayload: { items: [] },
    checkpointsPayload: [],
    eventsPayload: { events: [] },
    monitorPayload: monitorPayload({
      summary: {
        total_tasks: 0,
        active_tasks: 0,
        failed_tasks: 0,
        stale_tasks: 0,
        recoverable_tasks: 0,
        leased_tasks: 0,
        actionable_tasks: 0,
        error_events: 0,
        warning_events: 0,
        recent_event_count: 0,
      },
    }),
  });
}

export function mockTaskEvents(payload = taskEventsPayload()) {
  axios.get.mockResolvedValueOnce({
    data: {
      data: payload,
    },
  });
}

export function mockFilteredRevisionTaskEvents() {
  mockTaskEvents(
    taskEventsPayload({
      events: [
        {
          id: "revision:event-filtered",
          task_id: "rev-batch-1",
          task_type: "low_score_revision_batch",
          novel_id: "novel-1",
          event_type: "revision_item_failed",
          severity: "error",
          chapter_number: 2,
          message: "第二章修订失败",
          created_at: "2026-05-11T00:11:00Z",
          content_included: false,
        },
      ],
      summary: {
        event_count: 1,
        total_event_count: 1,
        error_count: 1,
        warning_count: 0,
      },
      pagination: {
        limit: 6,
        offset: 0,
        returned_count: 1,
        total_count: 1,
        has_more: false,
        next_offset: null,
      },
      filters: {
        task_type: "low_score_revision_batch",
        severity: "error",
        event_type: "",
      },
    }),
  );
}

export function mockRevisionBatchTaskDetail(
  payload = revisionBatchTaskDetailPayload(),
) {
  axios.get.mockResolvedValueOnce({
    data: {
      data: payload,
    },
  });
}

export function mockOlderGenerationTaskEventPage() {
  mockTaskEvents(
    taskEventsPayload({
      events: [
        {
          id: "generation:event-older",
          task_id: "task-1",
          task_type: "generation",
          novel_id: "novel-1",
          event_type: "task_completed",
          severity: "info",
          chapter_number: 6,
          message: "全书生成完成",
          created_at: "2026-05-11T00:10:00Z",
          content_included: false,
        },
      ],
      summary: {
        event_count: 1,
        total_event_count: 3,
        error_count: 0,
        warning_count: 0,
      },
      pagination: {
        limit: 6,
        offset: 2,
        returned_count: 1,
        total_count: 3,
        has_more: false,
        next_offset: null,
      },
    }),
  );
}

export function mockEmptyTimeRangeTaskEvents() {
  mockTaskEvents(
    taskEventsPayload({
      events: [],
      summary: {
        event_count: 0,
        total_event_count: 0,
        error_count: 0,
        warning_count: 0,
      },
      pagination: {
        limit: 6,
        offset: 0,
        returned_count: 0,
        total_count: 0,
        has_more: false,
        next_offset: null,
      },
      filters: {
        time_range: "24h",
      },
    }),
  );
}
