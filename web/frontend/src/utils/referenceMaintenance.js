export function maintenanceResponseData(responseData, fallback = {}) {
  return responseData?.data || responseData || fallback;
}

export function successfulMaintenanceResponseData(
  responseData,
  fallback = null,
) {
  if (responseData?.success === false) return fallback;
  return maintenanceResponseData(responseData, fallback);
}

export function watchFolderToastMessage(data = {}) {
  return data.message || `导入${data.imported}部，跳过${data.skipped}部`;
}

export function watchFolderToastLevel(data = {}) {
  return data.imported > 0 ? "success" : "info";
}

export function duplicateGroupsFromData(data = {}) {
  return data.duplicate_groups || [];
}

export function duplicateStatsFromData(data = {}) {
  return data.stats || null;
}

export function defaultDuplicateSelection(groups = []) {
  const selectedIds = [];
  for (const group of groups) {
    if (
      (group.match_type === "content_exact" ||
        group.match_type === "title_exact") &&
      group.items.length > 1
    ) {
      for (let index = 1; index < group.items.length; index++) {
        selectedIds.push(group.items[index].id);
      }
    }
  }
  return selectedIds;
}

export function duplicateScanToastMessage(groups = [], stats = {}) {
  if (groups.length === 0) return "🎉 未发现重复小说！";
  return `发现 ${stats.content_exact_groups}组内容相同、${stats.title_exact_groups}组标题相同、${stats.content_similar_groups}组内容相似、${stats.title_fuzzy_groups}组标题相似`;
}

export function duplicateScanToastLevel(groups = []) {
  return groups.length === 0 ? "success" : "info";
}

export function batchClassifyToastMessage(result = {}) {
  return `分类完成：共 ${result.total_unclassified} 部未分类，成功分类 ${result.classified} 部`;
}

export function batchClassifyToastLevel(result = {}) {
  return result.classified > 0 ? "success" : "info";
}

export function resultMessage(result = {}, fallback) {
  return result?.message || fallback;
}
