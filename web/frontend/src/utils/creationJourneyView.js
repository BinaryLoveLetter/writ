export function normalizeWorkflowPayload(response) {
  const data = response?.data || response || {};
  return {
    novelId: data.novel_id || data.novelId || "",
    mode: data.mode || "standard",
    primaryAction: data.primary_action || data.primaryAction || null,
    blockedReason: data.workflow_blocked_reason || data.blocked_reason || null,
    steps: Array.isArray(data.workflow_steps || data.steps)
      ? (data.workflow_steps || data.steps).map((step) => ({
          key: step.key || step.step_key || "",
          label: step.label || "",
          description: step.description || "",
          status: step.status || "pending",
          derivedStatus: step.derived_status || step.status || "pending",
          event: step.event || "open-novel",
          required: step.required !== false,
        }))
      : [],
    summary: data.summary || {},
  };
}

export function workflowCompletion(workflow) {
  const steps = workflow?.steps || [];
  return {
    completed: steps.filter((step) => step.status === "complete").length,
    skipped: steps.filter((step) => step.status === "skipped").length,
    total: steps.length,
  };
}

export function workflowStatusLabel(status) {
  return (
    {
      complete: "已完成",
      active: "进行中",
      blocked: "被阻断",
      skipped: "已跳过",
      pending: "待开始",
    }[status] || "待开始"
  );
}
