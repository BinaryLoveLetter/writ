export function priorityRank(priority) {
  return { blocker: 0, warning: 1, ready: 2 }[priority] ?? 3;
}

export function priorityText(priority) {
  return (
    { blocker: "阻断", warning: "待优化", ready: "可复核" }[priority] || "未知"
  );
}

export function selfCheckStatusText(status) {
  return (
    {
      missing: "缺失自检",
      invalid: "自检异常",
      low_score: "自检低分",
      ok: "自检通过",
    }[status] || "待复核"
  );
}

export function executionStatusText(status) {
  return (
    {
      pending: "排队中",
      running: "执行中",
      cancel_requested: "正在取消",
      cancelled: "已取消",
      completed: "已完成",
      completed_with_issues: "已完成，有异常",
      failed: "失败",
      skipped: "已跳过",
    }[status] || "未知"
  );
}

export function isRevisionBatchTerminal(status) {
  return ["completed", "completed_with_issues", "failed", "cancelled"].includes(
    status,
  );
}

export function revisionBatchTerminalToast(status) {
  if (status === "cancelled") return "批量修订任务已取消";
  if (status === "failed") return "批量修订任务失败";
  if (status === "completed_with_issues") return "批量修订已完成，但有异常项";
  return "批量修订低分章节已完成";
}

export function visibleInterventionChapters(chapters, limit = 8) {
  return [...(chapters || [])]
    .sort(
      (left, right) =>
        priorityRank(left.priority) - priorityRank(right.priority),
    )
    .slice(0, limit);
}

export function actionableSelfCheckItems(selfCheckPlan, limit = 4) {
  return (selfCheckPlan?.chapters || [])
    .filter((item) => item.status !== "ok")
    .slice(0, limit);
}

export function canExecuteQueuePreview(queuePreview) {
  return Boolean(
    queuePreview?.summary?.estimated_llm_calls > 0 &&
    queuePreview?.items?.some((item) => item.llm_required_for_next_step),
  );
}

export function canCreateRevisionDraftFromQueue(queuePreview) {
  return Boolean(
    queuePreview?.action_type === "revise_low_score_chapters" &&
    queuePreview?.items?.some((item) => item.requires_revision),
  );
}

export function canExecuteRevisionBatchFromQueue(queuePreview) {
  return Boolean(
    queuePreview?.action_type === "revise_low_score_chapters" &&
    (queuePreview?.summary?.revision_count || 0) > 1,
  );
}

export function canApplyRevisionDraftResult(
  revisionDraft,
  revisionApplyResult,
) {
  return Boolean(
    revisionDraft?.draft_content &&
    revisionDraft?.chapter_number &&
    !revisionApplyResult,
  );
}

export function canRollbackRevisionResult(revisionApplyResult, rollbackResult) {
  return Boolean(
    revisionApplyResult?.revision_id &&
    revisionApplyResult?.rollback_available &&
    !rollbackResult,
  );
}

export function revisionDraftPreviewText(revisionDraft, maxLength = 180) {
  const text = revisionDraft?.draft_content || "";
  return text.length > maxLength ? `${text.slice(0, maxLength)}...` : text;
}

export function revisionApplyStatusLabel(revisionApplyResult) {
  if (!revisionApplyResult) return "";
  if (revisionApplyResult.passed_after_apply) return "复检通过";
  if (revisionApplyResult.self_check_status === "failed") return "复检失败";
  return "需继续复核";
}

export function estimatedQueueLlmCalls(queuePreview) {
  return (
    queuePreview?.summary?.estimated_total_llm_calls ??
    (queuePreview?.summary?.estimated_llm_calls || 0) +
      (queuePreview?.summary?.estimated_revision_llm_calls || 0)
  );
}

export function canCancelRevisionBatchResult(revisionBatchResult) {
  return Boolean(
    revisionBatchResult?.batch_id &&
    ["pending", "running", "cancel_requested"].includes(
      revisionBatchResult?.status,
    ) &&
    revisionBatchResult?.status !== "cancel_requested",
  );
}

export function canRetryRevisionBatchResult(revisionBatchResult) {
  return Boolean(
    revisionBatchResult?.batch_id &&
    isRevisionBatchTerminal(revisionBatchResult?.status) &&
    (revisionBatchResult?.summary?.failed_count || 0) > 0,
  );
}

export function canResumeRevisionBatchResult(revisionBatchResult) {
  return Boolean(
    revisionBatchResult?.batch_id &&
    revisionBatchResult?.recoverable &&
    ["pending", "running"].includes(revisionBatchResult?.status),
  );
}

export function revisionDraftTarget(queuePreview) {
  return (
    queuePreview?.items?.find((item) => item.requires_revision) ||
    queuePreview?.items?.[0]
  );
}

export function revisionBatchStartLimit(queuePreview, maxLimit = 5) {
  return Math.min(
    queuePreview?.summary?.revision_count || queuePreview?.items?.length || 1,
    maxLimit,
  );
}

export function selfCheckQueueParams(actionType, limit = 8) {
  return {
    action_type: actionType,
    limit,
  };
}

export function restoredRevisionQueuePreview(revisionBatchResult) {
  return {
    action_type: "revise_low_score_chapters",
    summary: {
      total_items: revisionBatchResult?.summary?.total_items || 0,
      estimated_total_llm_calls:
        revisionBatchResult?.summary?.estimated_llm_calls || 0,
    },
    items: [],
  };
}

export function chapterInterventionResponseData(responseData, fallback = null) {
  return responseData?.data || responseData || fallback;
}

export function chapterInterventionResponseFromAxios(response) {
  return chapterInterventionResponseData(response.data);
}

export function assignInterventionResponses(
  stateRefs,
  interventionRes,
  selfCheckRes,
) {
  const data = chapterInterventionResponseFromAxios(interventionRes);
  stateRefs.summary.value = data.summary || {};
  stateRefs.chapters.value = data.chapters || [];
  stateRefs.selfCheckPlan.value =
    chapterInterventionResponseFromAxios(selfCheckRes);
}

export function resetQueueExecutionState(stateRefs) {
  stateRefs.executionResult.value = null;
  stateRefs.revisionDraft.value = null;
  stateRefs.revisionApplyResult.value = null;
  stateRefs.rollbackResult.value = null;
  stateRefs.revisionBatchResult.value = null;
  stateRefs.batchRollbackResults.value = {};
}

export function resetInterventionState(stateRefs) {
  stateRefs.summary.value = {};
  stateRefs.chapters.value = [];
  stateRefs.selfCheckPlan.value = null;
  stateRefs.queuePreview.value = null;
  resetQueueExecutionState(stateRefs);
}

export function rollbackRevisionPayload() {
  return {
    confirm_rollback: true,
  };
}
