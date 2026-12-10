function responseDetail(error) {
  const detail = error?.response?.data?.detail;
  if (Array.isArray(detail)) {
    return detail
      .map((item) => item?.msg || item?.message || JSON.stringify(item))
      .join("；");
  }
  if (detail && typeof detail === "object") {
    return detail.message || detail.error || JSON.stringify(detail);
  }
  return detail || "";
}

function statusAdvice(status) {
  if (status === 400) return "请检查章节数、字数、并发数和上下文窗口设置。";
  if (status === 401) return "登录或访问令牌已失效，请重新输入访问令牌。";
  if (status === 403) return "当前账号无权执行该生成操作。";
  if (status === 404) return "目标任务或断点不存在，建议刷新后重试。";
  if (status === 409)
    return "已有冲突任务或状态不允许当前操作，请先查看任务中心。";
  if (status === 422) return "请求参数未通过校验，请检查生成配置。";
  if (status === 429) return "请求过于频繁，请稍等后重试。";
  if (status >= 500) return "后端服务异常，建议稍后重试或查看服务日志。";
  return "";
}

export function readableGeneratorError(actionLabel, error) {
  if (error?.response) {
    const status = error.response.status;
    const detail = responseDetail(error);
    const advice = statusAdvice(status);
    return [`${actionLabel}失败（HTTP ${status}）`, detail, advice]
      .filter(Boolean)
      .join("：");
  }

  if (error?.request) {
    return `${actionLabel}失败：没有收到后端响应，请确认本地服务正在运行、网络未断开。`;
  }

  return `${actionLabel}失败：${error?.message || "未知错误"}`;
}
