export function createRevisionBatchResult({
  chapterNumber,
  executionStatus,
  revisionId = "",
  rollbackAvailable = false,
  passedAfterApply,
  overallScoreBefore,
  overallScoreAfter = null,
  overallRatingAfter,
  error,
}) {
  return {
    chapter_id: `chapter-${chapterNumber}`,
    chapter_number: chapterNumber,
    title: `Chapter ${chapterNumber}`,
    status_before: "low_score",
    execution_status: executionStatus,
    revision_id: revisionId,
    rollback_available: rollbackAvailable,
    ...(passedAfterApply === undefined
      ? {}
      : { passed_after_apply: passedAfterApply }),
    overall_score_before: overallScoreBefore,
    overall_score_after: overallScoreAfter,
    ...(overallRatingAfter ? { overall_rating_after: overallRatingAfter } : {}),
    ...(error === undefined ? {} : { error }),
    content_included: false,
    draft_content_included: false,
    check_result_included: false,
  };
}

export function createRevisionBatchPayload({
  status,
  recoverable,
  completedCount,
  failedCount = 0,
  skippedCount = 0,
  pendingCount,
  llmCalls = true,
  llmCallsPerformed,
  rollbackAvailableCount,
  passedCount,
  results,
}) {
  return {
    batch_id: "batch-1",
    novel_id: "novel-1",
    status,
    ...(recoverable === undefined ? {} : { recoverable }),
    llm_calls: llmCalls,
    content_included: false,
    draft_content_included: false,
    check_result_included: false,
    summary: {
      total_items: 2,
      completed_count: completedCount,
      failed_count: failedCount,
      skipped_count: skippedCount,
      pending_count: pendingCount,
      estimated_llm_calls: 4,
      llm_calls_performed: llmCallsPerformed,
      max_llm_calls: 4,
      auto_apply: true,
      rerun_self_check: true,
      rollback_available_count: rollbackAvailableCount,
      passed_count: passedCount,
    },
    results,
  };
}
