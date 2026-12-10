export function formatDatabaseSize(bytes) {
  if (!bytes || bytes <= 0) return "0 B";
  const k = 1024;
  const sizes = ["B", "KB", "MB", "GB"];
  const index = Math.floor(Math.log(bytes) / Math.log(k));
  return `${Math.round((bytes / Math.pow(k, index)) * 100) / 100} ${
    sizes[index]
  }`;
}

export function databaseResponseData(responseData, fallback = null) {
  return responseData?.data || responseData || fallback;
}

export function databaseInfoFromResponse(responseData) {
  return databaseResponseData(responseData, null);
}

export function databaseBackupsFromResponse(responseData) {
  const data = databaseResponseData(responseData, []);
  return Array.isArray(data) ? data : [];
}

export function databaseBackupStrategyFromResponse(responseData) {
  return databaseResponseData(responseData, null);
}

export function exportDatabasePayload(targetPath = "") {
  return {
    target_path: targetPath || undefined,
  };
}

export function importDatabasePayload(sourcePath) {
  return {
    source_path: sourcePath,
  };
}

export function exportDatabasePath(responseData, fallback = "") {
  const data = databaseResponseData(responseData, {});
  return data.export_path || fallback;
}

export function exportDatabaseToastMessage(responseData) {
  return `导出成功: ${exportDatabasePath(responseData)}`;
}

export function autoBackupSettingsFromResponse(responseData, fallback) {
  return databaseResponseData(responseData, fallback);
}
