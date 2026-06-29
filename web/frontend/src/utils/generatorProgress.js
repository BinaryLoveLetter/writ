export function isRunningGenerationStatus(status) {
  return status === "paused" || status === "running" || status === "pending";
}

export function normalizedGenerationProgress(progress = {}, defaults = {}) {
  return {
    task_id: progress.task_id || defaults.task_id || null,
    progress_percent:
      progress.progress_percent ?? defaults.progress_percent ?? 0,
    completed_chapters:
      progress.completed_chapters ?? defaults.completed_chapters ?? 0,
    failed_chapters: progress.failed_chapters ?? defaults.failed_chapters ?? 0,
    estimated_time_remaining:
      progress.estimated_time_remaining ??
      defaults.estimated_time_remaining ??
      null,
  };
}

export function generatorResponseData(responseData, fallback = null) {
  return responseData?.data || fallback;
}

export function generatorListResponseData(responseData, fallback = []) {
  return responseData?.data || fallback;
}

export function pipelineStartData(responseData, fallback = {}) {
  return generatorResponseData(responseData, fallback);
}

export function checkpointList(responseData) {
  return generatorListResponseData(responseData);
}

export function resumeTaskData(responseData, fallback = {}) {
  return generatorResponseData(responseData, fallback);
}
