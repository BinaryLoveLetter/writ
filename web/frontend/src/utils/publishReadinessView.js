export function formatNumber(value) {
  const number = Number(value || 0);
  return Number.isInteger(number) ? String(number) : number.toFixed(1);
}

export function severityText(severity) {
  const labels = {
    blocker: "阻断",
    warning: "警告",
    info: "提示",
  };
  return labels[severity] || severity || "未知";
}

export function issueKey(issue) {
  return `${issue.code}-${issue.chapter_number || "all"}-${issue.message}`;
}

export function thresholdValue(item) {
  if (Object.prototype.hasOwnProperty.call(item, "value")) {
    return `${item.value} ${item.unit || ""}`.trim();
  }
  return item.severity || "";
}

export function verdictText(verdict) {
  return (
    {
      pass: "可发布",
      needs_edit: "需修改",
      reject: "不可发布",
    }[verdict] ||
    verdict ||
    "未知"
  );
}

export function reasonText(reason) {
  const labels = {
    "sample.baseline": "基线抽样",
    "chapter.low_word_count": "章节偏短",
    "rhythm.low_hook_rate": "结尾钩子",
    "rhythm.low_conflict_rate": "冲突不足",
    "self_checks.incomplete": "自检缺失",
    "outlines.missing_for_written": "大纲缺失",
  };
  return labels[reason] || reason;
}

export function publishReadinessResponseData(responseData, fallback = null) {
  return responseData?.data || responseData || fallback;
}

export function calibrationIssueTags(tagsText = "") {
  return tagsText
    .split(",")
    .map((tag) => tag.trim())
    .filter(Boolean);
}

export function calibrationPayload(form = {}, tagsText = "") {
  return {
    manual_verdict: form.manual_verdict,
    reviewer: form.reviewer,
    notes: form.notes,
    issue_tags: calibrationIssueTags(tagsText),
  };
}
