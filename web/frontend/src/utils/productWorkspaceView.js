export const OPERATION_ACTION_COPY = {
  inspect_background_tasks: { label: "处理任务", hint: "打开任务中心" },
  retry_failed_chapters: { label: "重试章节", hint: "打开任务中心" },
  review_publish_readiness: { label: "查看发布", hint: "打开发布检查" },
  repair_semantic_retrieval_dependencies: {
    label: "修复语义检索",
    hint: "打开参考资料诊断",
  },
  inspect_live_run_failure: { label: "查看失败", hint: "打开任务中心" },
  review_narrative_context_readiness: {
    label: "叙事上下文",
    hint: "查看作品诊断",
  },
};

export function formatWords(value) {
  const words = Number(value || 0);
  if (words >= 10000) return `${(words / 10000).toFixed(1)} 万字`;
  return `${words.toLocaleString()} 字`;
}

export function levelLabel(level) {
  if (level === "error") return "异常";
  if (level === "warning") return "关注";
  if (level === "active") return "运行";
  if (level === "ok") return "稳定";
  return "未知";
}

export function operationsHealthLevelLabel(level) {
  if (level === "error") return "需要处理";
  if (level === "warning") return "需要关注";
  if (level === "active") return "运行中";
  if (level === "ok") return "稳定";
  return "未检查";
}

export function readinessStatusLabel(status) {
  if (status === "passed") return "通过";
  if (status === "blocked") return "阻断";
  if (status === "warning") return "警告";
  if (status === "needs_review") return "待审";
  if (status === "not_selected") return "未选";
  return "未检";
}

export function semanticStatusLabel(status) {
  if (status === "ready") return "可用";
  if (status === "degraded") return "降级";
  if (status === "unavailable") return "异常";
  if (status === "not_checked") return "未检";
  return "未知";
}

export function narrativeStatusLabel(status) {
  if (status === "preview_ready") return "预览";
  if (status === "ready") return "就绪";
  if (status === "blocked") return "阻断";
  if (status === "unavailable") return "异常";
  if (status === "not_selected") return "未选";
  return "未知";
}

export function operationActionTitle(action) {
  return OPERATION_ACTION_COPY[action?.code]?.label || "查看详情";
}

export function operationActionHint(action) {
  return OPERATION_ACTION_COPY[action?.code]?.hint || "打开作品";
}

export function operationActionEvent(action) {
  const code = action?.code || "";
  if (code === "repair_semantic_retrieval_dependencies")
    return "open-references";
  if (code === "review_publish_readiness") return "open-readiness";
  if (code === "review_narrative_context_readiness") return "open-narrative";
  if (
    code === "inspect_background_tasks" ||
    code === "retry_failed_chapters" ||
    code === "inspect_live_run_failure"
  ) {
    return "open-tasks";
  }
  return "open-novel";
}

export function savedStatusLabel(saved) {
  return saved ? "已存" : "未存";
}

export function workspaceResponseData(responseData, fallback = null) {
  return responseData?.data || responseData || fallback;
}

export function operationsSummaryUrl(novelId = "") {
  if (!novelId) return "/generator/operations-summary";
  return `/generator/operations-summary?novel_id=${encodeURIComponent(
    novelId,
  )}`;
}

export function workspaceTaskHint({
  activeTaskCount = 0,
  checkpointCount = 0,
  failedTaskCount = 0,
} = {}) {
  if (activeTaskCount > 0)
    return "有后台任务需要关注，可进入作品详情处理暂停、继续、取消或修订恢复。";
  if (checkpointCount > 0) return "存在可恢复断点，建议优先恢复后再继续生成。";
  if (failedTaskCount > 0)
    return "存在异常任务，建议查看失败章节、修订批次和任务日志。";
  return "当前作品暂无后台任务风险。";
}

export function workspaceNextActions({ checkpointCount = 0, readiness } = {}) {
  return [
    {
      type: "tasks",
      event: "open-tasks",
      label: checkpointCount > 0 ? "恢复断点" : "查看任务",
      description:
        checkpointCount > 0 ? "继续未完成生成" : "检查生成与修订状态",
    },
    {
      type: "readiness",
      event: "open-readiness",
      label: readiness?.passed ? "复核发布" : "运行发布检查",
      description: readiness?.passed ? "查看导出前结果" : "定位阻断项",
    },
    {
      type: "export",
      event: "open-export",
      label: "发布导出",
      description: "通过发布门槛后下载成稿",
    },
  ];
}
