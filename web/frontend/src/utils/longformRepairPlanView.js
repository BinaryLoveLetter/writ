export function longformRepairPlanResponseData(responseData, fallback = null) {
  return responseData?.data || responseData || fallback;
}

export function repairPlanStatusText(status) {
  return (
    {
      blocked: "阻断",
      action_required: "需处理",
      pending: "待推进",
      waiting_confirmation: "待确认",
      waiting_batch_start: "待启动",
      running: "运行中",
      completed: "已完成",
      failed: "失败",
      cancelled: "已取消",
      completed_with_issues: "完成但有问题",
      review: "需复核",
      ready: "可继续",
      ready_to_smoke: "可烟测",
      batch_created: "已建批次",
      batch_started: "已启动",
      batch_already_exists: "批次已存在",
      observed: "已巡检",
      ready_for_next_batch: "待确认下一批",
      target_completed: "目标完成",
      terminal_batch_requires_recovery: "需恢复批次",
      repair_required: "需修复",
      run_terminal: "长跑已结束",
      not_applicable: "不适用",
    }[status] ||
    status ||
    "未知"
  );
}

export function repairPlanSeverityText(severity) {
  return (
    {
      blocker: "阻断",
      warning: "警告",
      info: "提示",
    }[severity] ||
    severity ||
    "未知"
  );
}

export function repairPlanSourceText(source) {
  return (
    {
      publish_readiness: "发布就绪",
      self_check_queue: "章节自检",
      longform_production: "千万字闸门",
      generation_readiness: "生成准备度",
    }[source] ||
    source ||
    "本地检查"
  );
}

export function repairPlanItemKey(item = {}) {
  return [
    item.id,
    item.repair_type,
    item.chapter_number || "novel",
    ...(item.issue_codes || []),
  ]
    .filter(Boolean)
    .join(":");
}

export function flattenRepairPlanItems(plan = null) {
  if (!plan || typeof plan !== "object") return [];
  return (plan.repair_batches || []).flatMap((batch) => batch.items || []);
}

export function normalizeRepairTarget(target = "") {
  const value = String(target || "").trim();
  if (!value || !value.startsWith("/") || value.startsWith("//")) return "";
  const lower = value.toLowerCase();
  if (
    lower.includes("api_key") ||
    lower.includes("access_token") ||
    lower.includes("token=") ||
    lower.includes("authorization") ||
    lower.includes("bearer") ||
    lower.includes("password") ||
    lower.includes("secret")
  ) {
    return "";
  }
  if (
    value.startsWith("/api/") ||
    value.startsWith("/editor") ||
    value.startsWith("/novels") ||
    value.startsWith("/batches") ||
    value.startsWith("/characters")
  ) {
    return value;
  }
  return "";
}

export function apiRequestPathFromRepairTarget(target = "") {
  const safeTarget = normalizeRepairTarget(target);
  if (!safeTarget.startsWith("/api/") || safeTarget.includes("{")) return "";
  return safeTarget.replace(/^\/api/, "") || "";
}

export function isConcreteRepairTarget(target = "") {
  const safeTarget = normalizeRepairTarget(target);
  return Boolean(safeTarget && !safeTarget.includes("{"));
}

export function repairTargetText(target = "") {
  const safeTarget = normalizeRepairTarget(target);
  if (!safeTarget) return "";
  if (safeTarget.includes("{")) return "需选择批次";
  if (safeTarget.startsWith("/api/")) return "查看接口";
  if (safeTarget.startsWith("/editor")) return "打开编辑器";
  if (safeTarget.startsWith("/novels")) return "打开小说";
  if (safeTarget.startsWith("/batches")) return "打开批次";
  if (safeTarget.startsWith("/characters")) return "打开角色";
  return "打开";
}

export function canRunLocalRepairAction(action = {}) {
  if (!action || action.requires_llm) return false;
  if (
    action.type !== "rerun_generation_readiness" &&
    action.type !== "rerun_publish_readiness"
  ) {
    return false;
  }
  return Boolean(apiRequestPathFromRepairTarget(action.target));
}

export function repairExecutionStepStatusText(status) {
  return (
    {
      ready: "可执行",
      blocked: "受阻",
      awaiting_confirmation: "待确认",
      waiting_for_batch: "待选择批次",
      completed: "已完成",
      scheduled: "已调度",
      skipped: "已跳过",
      failed: "失败",
    }[status] ||
    status ||
    "未知"
  );
}

export function repairExecutionStepKey(step = {}) {
  return `${step.type || "step"}:${step.status || "unknown"}:${step.target || ""}`;
}

export function hasRepairExecutionStep(queue = null, stepType = "") {
  return Boolean((queue?.steps || []).some((step) => step?.type === stepType));
}
