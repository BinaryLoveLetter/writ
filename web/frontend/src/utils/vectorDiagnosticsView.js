export function formatNumber(value) {
  if (value == null) return "0";
  return Number(value).toLocaleString();
}

export function vectorDiagnosticsFromResponse(responseData, fallback = null) {
  if (responseData?.success === false) return fallback;
  if (Object.prototype.hasOwnProperty.call(responseData || {}, "data")) {
    return responseData.data ?? fallback;
  }
  return responseData ?? fallback;
}

export function readinessClass(readiness) {
  if (readiness === "ready") return "ready";
  if (readiness === "degraded") return "degraded";
  if (readiness === "not_built") return "not-built";
  return "unavailable";
}

export function readinessIcon(readiness) {
  if (readiness === "ready") return "✅";
  if (readiness === "degraded") return "⚠️";
  if (readiness === "not_built") return "📭";
  return "❌";
}

export function readinessLabel(readiness) {
  if (readiness === "ready") return "语义检索就绪 — 向量索引和模型均正常";
  if (readiness === "degraded") return "语义检索降级 — 索引存在但模型未就绪";
  if (readiness === "not_built") return "索引未构建 — 尚未创建向量索引";
  return "语义检索不可用 — 依赖缺失或索引损坏";
}

export function readinessStatusText(readiness) {
  if (readiness === "ready") return "可用";
  if (readiness === "degraded") return "降级";
  if (readiness === "not_built") return "未构建";
  return "异常";
}

export function severityLabel(severity) {
  const map = {
    critical: "🔴 阻断",
    error: "🟠 错误",
    warning: "🟡 警告",
    info: "🔵 提示",
  };
  return map[severity] || severity;
}

export function runtimeChecked(runtime) {
  return runtime != null && runtime.model_checked === true;
}

export function modelPassed(runtime) {
  return runtime != null && runtime.semantic_search_ready === true;
}
