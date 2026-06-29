export function workspaceTaskSnapshotsPayload() {
  return {
    items: [
      {
        task_id: "task-1",
        task_type: "generation",
        novel_id: "novel-1",
        status: "paused",
        is_terminal: false,
      },
      {
        task_id: "rev-batch-1",
        task_type: "low_score_revision_batch",
        novel_id: "novel-1",
        status: "completed_with_issues",
        is_terminal: true,
      },
    ],
  };
}

export function workspaceCheckpointsPayload() {
  return [
    {
      task_id: "task-1",
      novel_id: "novel-1",
      completed_chapters: 3,
      total_chapters: 8,
    },
  ];
}

export function workspaceOperationsSummaryPayload() {
  return {
    health: {
      level: "error",
      label: "需要处理",
      message: "后台任务或发布门槛存在阻断项",
    },
    summary: {
      task_health_level: "error",
      readiness_status: "blocked",
      semantic_status: "degraded",
      narrative_context_status: "blocked",
      narrative_go_no_go_saved: true,
      narrative_shadow_prompt_audit_saved: true,
      manual_action_count: 4,
    },
    manual_actions: [
      { code: "inspect_background_tasks", severity: "error" },
      { code: "review_publish_readiness", severity: "warning" },
      {
        code: "repair_semantic_retrieval_dependencies",
        severity: "warning",
      },
      {
        code: "review_narrative_context_readiness",
        severity: "warning",
      },
    ],
    content_included: false,
  };
}

export function workspacePublishReadinessPayload() {
  return {
    passed: false,
    score: 76,
    summary: {
      blockers: 1,
      warnings: 2,
    },
  };
}

export function workspaceNovelTwoOperationsSummaryPayload() {
  return {
    health: {
      level: "warning",
      label: "Needs review",
      message: "Publish readiness needs review",
    },
    summary: {
      task_health_level: "ok",
      readiness_status: "warning",
      semantic_status: "ready",
      manual_action_count: 1,
    },
    manual_actions: [{ code: "review_publish_readiness", severity: "warning" }],
    content_included: false,
  };
}

export function workspaceNovelTwoPublishReadinessPayload() {
  return {
    passed: false,
    score: 88,
    summary: { blockers: 0, warnings: 1 },
  };
}
