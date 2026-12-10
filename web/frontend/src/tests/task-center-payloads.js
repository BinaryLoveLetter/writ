export function generationTaskSnapshotPayload(overrides = {}) {
  return {
    task_id: "task-1",
    task_type: "generation",
    novel_id: "novel-1",
    status: "paused",
    is_terminal: false,
    persisted: true,
    recovered_from_db: true,
    progress_percent: 50,
    summary: {
      current_chapter: 3,
      total_chapters: 6,
      completed_chapters: 3,
      failed_chapters: 1,
      failed_chapter_numbers: [4],
      estimated_time_remaining: 120,
      seconds_since_update: 980,
      is_stale: true,
      has_checkpoint: true,
      checkpoint_completed_chapters: 3,
      checkpoint_total_chapters: 6,
      event_count: 2,
      warning_count: 1,
      error_count: 0,
    },
    controls: {
      can_cancel: true,
      can_pause: false,
      can_resume: true,
      can_retry: true,
    },
    routes: {
      resume: "/api/generator/continue/task-1",
      retry: "/api/generator/resume/task-1",
      cancel: "/api/generator/cancel/task-1",
    },
    recovery_hint: "任务心跳超时，可优先使用最近断点恢复。",
    ...overrides,
  };
}

export function revisionBatchSnapshotPayload(overrides = {}) {
  return {
    task_id: "rev-batch-1",
    task_type: "low_score_revision_batch",
    novel_id: "novel-1",
    status: "completed_with_issues",
    is_terminal: true,
    progress_percent: 50,
    summary: {
      total_items: 2,
      completed_count: 1,
      failed_count: 1,
      pending_count: 0,
      skipped_count: 0,
      llm_calls_performed: 2,
      max_llm_calls: 4,
    },
    controls: {
      can_cancel: false,
      can_resume: false,
      can_retry: true,
    },
    routes: {
      retry: "/api/chapters/revision-batches/rev-batch-1/retry-failed",
    },
    ...overrides,
  };
}

export function taskSnapshotsPayload(overrides = {}) {
  return {
    items: [generationTaskSnapshotPayload(), revisionBatchSnapshotPayload()],
    ...overrides,
  };
}

export function checkpointsPayload(overrides = {}) {
  return [
    {
      task_id: "task-1",
      novel_id: "novel-1",
      completed_chapters: 3,
      total_chapters: 6,
      ...overrides,
    },
  ];
}

export function monitorPayload(overrides = {}) {
  return {
    health: {
      level: "error",
      label: "需要处理",
      message: "1 个任务异常，2 条错误事件",
    },
    summary: {
      total_tasks: 2,
      active_tasks: 1,
      failed_tasks: 1,
      stale_tasks: 1,
      recoverable_tasks: 1,
      leased_tasks: 1,
      actionable_tasks: 2,
      error_events: 2,
      warning_events: 0,
      recent_event_count: 2,
      content_included: false,
    },
    attention_items: [monitorAttentionItemPayload()],
    recent_problem_events: [],
    content_included: false,
    ...overrides,
  };
}

export function monitorAttentionItemPayload(overrides = {}) {
  return {
    id: "monitor:generation:task-1",
    task_id: "task-1",
    task_type: "generation",
    status: "paused",
    severity: "warning",
    reasons: ["心跳超时", "可恢复"],
    message: "任务心跳超时，可优先使用最近断点恢复。",
    content_included: false,
    ...overrides,
  };
}

export function generationTaskEventPayload(overrides = {}) {
  return {
    id: "generation:event-1",
    task_id: "task-1",
    task_type: "generation",
    novel_id: "novel-1",
    event_type: "chapter_failed",
    severity: "error",
    chapter_number: 4,
    message: "章节失败，等待断点恢复",
    created_at: "2026-05-11T00:12:00Z",
    content_included: false,
    ...overrides,
  };
}

export function revisionTaskEventPayload(overrides = {}) {
  return {
    id: "revision:event-1",
    task_id: "rev-batch-1",
    task_type: "low_score_revision_batch",
    novel_id: "novel-1",
    event_type: "revision_item_failed",
    severity: "error",
    chapter_number: 2,
    message: "第二章修订失败",
    created_at: "2026-05-11T00:11:00Z",
    content_included: false,
    ...overrides,
  };
}

export function taskEventsPayload(overrides = {}) {
  return {
    events: [generationTaskEventPayload(), revisionTaskEventPayload()],
    summary: {
      event_count: 2,
      total_event_count: 2,
      error_count: 2,
      warning_count: 0,
    },
    pagination: {
      limit: 6,
      offset: 0,
      returned_count: 2,
      total_count: 2,
      has_more: false,
      next_offset: null,
    },
    content_included: false,
    ...overrides,
  };
}

export function revisionBatchTaskDetailPayload(overrides = {}) {
  return {
    task_id: "rev-batch-1",
    task_type: "low_score_revision_batch",
    content_included: false,
    detail: {
      summary: {
        total_items: 2,
        failed_count: 1,
        pending_count: 0,
      },
      items: [
        {
          chapter_id: "chapter-2",
          chapter_number: 2,
          title: "第二章",
          execution_status: "failed",
          error: "RuntimeError: details redacted",
          content_included: false,
          draft_content_included: false,
          check_result_included: false,
        },
      ],
    },
    ...overrides,
  };
}
