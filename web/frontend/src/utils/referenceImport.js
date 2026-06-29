export const SUPPORTED_DROP_EXTENSIONS = [
  ".txt",
  ".epub",
  ".pdf",
  ".mobi",
  ".azw3",
  ".html",
  ".htm",
];

export function appendFilesToFormData(formData, files, fieldName = "files") {
  for (const file of files || []) {
    formData.append(fieldName, file);
  }
  return formData;
}

export function isSupportedDropFile(fileName) {
  return SUPPORTED_DROP_EXTENSIONS.some((ext) => fileName.endsWith(ext));
}

export function appendSupportedDropFiles(formData, files) {
  for (const file of files || []) {
    if (isSupportedDropFile(file.name)) {
      formData.append("files", file);
    }
  }
  return formData;
}

export function parseLinkUrls(input) {
  return input
    .trim()
    .split("\n")
    .map((url) => url.trim())
    .filter((url) => url);
}

export function buildDirectoryImportPayload({
  directoryPath,
  recursive,
  autoAnalyze,
  maxFiles,
}) {
  return {
    directory: directoryPath.trim(),
    recursive,
    auto_analyze: autoAnalyze,
    max_files: maxFiles,
  };
}

export function buildLinksImportPayload(urls, autoAnalyze) {
  return {
    urls,
    auto_analyze: autoAnalyze,
  };
}

export function multipartUploadOptions(options = {}) {
  return {
    headers: { "Content-Type": "multipart/form-data" },
    ...options,
  };
}

export function referenceImportResponseData(response) {
  return response.data?.data || {};
}

export function responseData(response) {
  return referenceImportResponseData(response);
}

export function responseDataFromPayload(payload, fallback = {}) {
  return payload?.data || fallback;
}

export function uploadToastLevel(data) {
  return data.fail_count > 0 ? "warning" : "success";
}

export function uploadToastMessage(data, fallback = "上传成功") {
  return data.message || fallback;
}

export function importToastLevel(data) {
  return data.fail_count > 0 || data.failed > 0 ? "warning" : "success";
}

export function importToastMessage(data, fallback = "导入完成") {
  return data.message || fallback;
}

export function uploadResultsFromResponse(response) {
  return referenceImportResponseData(response).results || [];
}

export function errorDetail(error, fallback = "未知错误") {
  return error.response?.data?.detail || fallback;
}
