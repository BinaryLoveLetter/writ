export function yesNo(value) {
  return value ? "是" : "否";
}

export function percent(value) {
  if (value == null) return "0%";
  return `${Math.round(Number(value) * 100)}%`;
}

export function itemKey(item) {
  return `${item.code || item.type || "item"}-${
    item.message || item.reason || item.detail || ""
  }`;
}

export function shadowPromptRatio(latest, trend) {
  const value = latest?.summary?.token_ratio ?? trend?.summary?.avg_token_ratio;
  return value == null ? "0" : String(value);
}

export function readinessLabel(readiness) {
  return readiness?.ready ? "可进入旁路实验复核" : "暂不满足上下文包门槛";
}

export function blockerItems(readiness, promptPreview) {
  return [...(readiness?.blockers || []), ...(promptPreview?.blockers || [])];
}

export function warningItems(readiness, trend, promptPreview) {
  return [
    ...(readiness?.warnings || []),
    ...(trend?.warnings || []),
    ...(promptPreview?.warnings || []),
  ];
}

export function hasDiagnosticContent({
  diagnostics,
  readiness,
  trend,
  promptPreview,
}) {
  return Boolean(
    diagnostics?.content_included ||
    readiness?.content_included ||
    trend?.content_included ||
    promptPreview?.content_included,
  );
}

export function goNoGoTitle(ready) {
  return ready
    ? "鍙繘鍏ユ梺璺?shadow prompt 浜哄伐澶嶆牳"
    : "鏆備笉寤鸿杩涘叆鏃佽矾 shadow prompt";
}

export function responseErrorDetail(error, fallback = "未知错误") {
  return error.response?.data?.detail || error.message || fallback;
}

export function prefixedErrorMessage(prefix, error, fallback = "未知错误") {
  return `${prefix}: ${responseErrorDetail(error, fallback)}`;
}

export function exportPayload(data, format, fallbackFilename) {
  const payload = data?.data || {};
  return {
    content: payload.content || "",
    contentType: payload.content_type || "text/plain",
    filename: payload.filename || fallbackFilename,
    format: payload.format || format,
  };
}

export function exportStatusMessage({
  downloaded,
  format,
  prefix,
  unavailableSuffix,
}) {
  return `${prefix} ${format}${downloaded ? "" : unavailableSuffix}`;
}

export function emptyShadowPromptTrendResponse() {
  return {
    data: {
      data: {
        content_included: false,
        audit_count: 0,
        chapter_count: 0,
        summary: {},
        recent_audits: [],
      },
    },
  };
}

export function optionalShadowPromptAuditResponse(error) {
  if (error.response?.status === 404) return { data: { data: null } };
  throw error;
}

export function optionalShadowPromptTrendResponse(error) {
  if (error.response?.status === 404) return emptyShadowPromptTrendResponse();
  throw error;
}

export function normalizeDiagnosticsResponses([
  diagnosticsResp,
  readinessResp,
  trendResp,
  promptResp,
  goNoGoResp,
  snapshotsResp,
  shadowPromptLatestResp,
  shadowPromptTrendResp,
]) {
  return {
    diagnostics: diagnosticsResp.data?.data || {},
    readiness: readinessResp.data?.data || {},
    trend: trendResp.data?.data || {},
    promptPreview: promptResp.data?.data || {},
    goNoGoSnapshot: goNoGoResp.data?.data || {},
    snapshots: snapshotsResp.data?.data?.snapshots || [],
    shadowPromptLatest: shadowPromptLatestResp.data?.data || null,
    shadowPromptTrend: shadowPromptTrendResp.data?.data || {},
  };
}

export function assignDiagnosticsState(stateRefs, normalized) {
  stateRefs.diagnostics.value = normalized.diagnostics;
  stateRefs.readiness.value = normalized.readiness;
  stateRefs.trend.value = normalized.trend;
  stateRefs.promptPreview.value = normalized.promptPreview;
  stateRefs.goNoGoSnapshot.value = normalized.goNoGoSnapshot;
  stateRefs.snapshots.value = normalized.snapshots;
  stateRefs.shadowPromptLatest.value = normalized.shadowPromptLatest;
  stateRefs.shadowPromptTrend.value = normalized.shadowPromptTrend;
  stateRefs.loaded.value = true;
}

export function resetDiagnosticsStateRefs(stateRefs) {
  stateRefs.loaded.value = false;
  stateRefs.diagnostics.value = {};
  stateRefs.readiness.value = {};
  stateRefs.trend.value = {};
  stateRefs.promptPreview.value = {};
  stateRefs.goNoGoSnapshot.value = {};
  stateRefs.snapshots.value = [];
  stateRefs.shadowPromptLatest.value = null;
  stateRefs.shadowPromptTrend.value = {};
  stateRefs.drillResult.value = null;
  stateRefs.drillErrorMessage.value = "";
  stateRefs.snapshotMessage.value = "";
  stateRefs.shadowPromptMessage.value = "";
}

export function drillRangeSize(startChapter, endChapter) {
  const start = Number(startChapter);
  const end = Number(endChapter);
  if (!Number.isFinite(start) || !Number.isFinite(end)) return 0;
  return end - start + 1;
}

export function drillValidationMessage(
  startChapter,
  endChapter,
  evidenceLimit,
) {
  const start = Number(startChapter);
  const end = Number(endChapter);
  const limit = Number(evidenceLimit);
  if (!Number.isInteger(start) || start < 1) return "起始章必须大于等于 1。";
  if (!Number.isInteger(end) || end < 1) return "结束章必须大于等于 1。";
  if (end < start) return "结束章不能小于起始章。";
  if (drillRangeSize(start, end) > 20) return "单次 drill 最多 20 章。";
  if (!Number.isInteger(limit) || limit < 1 || limit > 20) {
    return "证据上限必须在 1-20 之间。";
  }
  return "";
}
