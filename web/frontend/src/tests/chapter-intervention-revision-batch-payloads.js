import {
  createRevisionBatchPayload,
  createRevisionBatchResult,
} from "./chapter-intervention-revision-batch-builders";

export * from "./chapter-intervention-revision-batch-builders";

export function createPendingRevisionBatchPayload({
  status = "pending",
  recoverable,
  llmCalls = false,
} = {}) {
  return createRevisionBatchPayload({
    status,
    recoverable,
    completedCount: 0,
    pendingCount: 2,
    llmCalls,
    llmCallsPerformed: 0,
    rollbackAvailableCount: 0,
    passedCount: 0,
    results: [
      createRevisionBatchResult({
        chapterNumber: 1,
        executionStatus: "pending",
        overallScoreBefore: 60,
      }),
      createRevisionBatchResult({
        chapterNumber: 2,
        executionStatus: "pending",
        overallScoreBefore: 62,
      }),
    ],
  });
}

export function createCompletedRevisionBatchPayload() {
  return createRevisionBatchPayload({
    status: "completed",
    completedCount: 2,
    pendingCount: 0,
    llmCallsPerformed: 4,
    rollbackAvailableCount: 2,
    passedCount: 2,
    results: [
      createRevisionBatchResult({
        chapterNumber: 1,
        executionStatus: "completed",
        revisionId: "rev-batch-1",
        rollbackAvailable: true,
        passedAfterApply: true,
        overallScoreBefore: 60,
        overallScoreAfter: 92,
        overallRatingAfter: "PASS",
      }),
      createRevisionBatchResult({
        chapterNumber: 2,
        executionStatus: "completed",
        revisionId: "rev-batch-2",
        rollbackAvailable: true,
        passedAfterApply: true,
        overallScoreBefore: 62,
        overallScoreAfter: 90,
        overallRatingAfter: "PASS",
      }),
    ],
  });
}

export function createCancelledRevisionBatchPayload() {
  return createRevisionBatchPayload({
    status: "cancelled",
    completedCount: 0,
    skippedCount: 2,
    pendingCount: 0,
    llmCalls: false,
    llmCallsPerformed: 0,
    rollbackAvailableCount: 0,
    passedCount: 0,
    results: [
      createRevisionBatchResult({
        chapterNumber: 1,
        executionStatus: "skipped",
        overallScoreBefore: 60,
        error: "cancelled_by_user",
      }),
      createRevisionBatchResult({
        chapterNumber: 2,
        executionStatus: "skipped",
        overallScoreBefore: 62,
        error: "cancelled_by_user",
      }),
    ],
  });
}

export function createFailedRevisionBatchPayload() {
  return createRevisionBatchPayload({
    status: "completed_with_issues",
    completedCount: 1,
    failedCount: 1,
    pendingCount: 0,
    llmCallsPerformed: 2,
    rollbackAvailableCount: 1,
    passedCount: 1,
    results: [
      createRevisionBatchResult({
        chapterNumber: 1,
        executionStatus: "completed",
        revisionId: "rev-batch-1",
        rollbackAvailable: true,
        passedAfterApply: true,
        overallScoreBefore: 60,
        overallScoreAfter: 92,
        overallRatingAfter: "PASS",
      }),
      createRevisionBatchResult({
        chapterNumber: 2,
        executionStatus: "failed",
        overallScoreBefore: 62,
        error: "RuntimeError: details redacted",
      }),
    ],
  });
}

export function createPartiallyCompletedRevisionBatchPayload({
  status = "pending",
  recoverable,
  pendingError,
} = {}) {
  return createRevisionBatchPayload({
    status,
    recoverable,
    completedCount: 1,
    pendingCount: 1,
    llmCallsPerformed: 2,
    rollbackAvailableCount: 1,
    passedCount: 1,
    results: [
      createRevisionBatchResult({
        chapterNumber: 1,
        executionStatus: "completed",
        revisionId: "rev-batch-1",
        rollbackAvailable: true,
        passedAfterApply: status === "pending" ? undefined : true,
        overallScoreBefore: 60,
        overallScoreAfter: 92,
        overallRatingAfter: status === "pending" ? undefined : "PASS",
      }),
      createRevisionBatchResult({
        chapterNumber: 2,
        executionStatus: "pending",
        overallScoreBefore: 62,
        error: pendingError,
      }),
    ],
  });
}
