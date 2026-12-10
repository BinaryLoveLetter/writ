export function nextActionPriorityText(priority) {
  return { high: "优先", medium: "建议", low: "可选" }[priority] || "建议";
}

export function nextActionsFromResponse(responseData, fallback = []) {
  const data = responseData?.data || responseData || {};
  return data.actions || fallback;
}
