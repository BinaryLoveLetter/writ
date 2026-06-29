/* eslint-disable no-console */
import { ref } from "vue";
import axios from "../utils/axios";
import {
  buildDirectoryImportPayload,
  buildLinksImportPayload,
  errorDetail,
  importToastLevel,
  importToastMessage,
  parseLinkUrls,
  referenceImportResponseData,
} from "../utils/referenceImport";
import { showToast } from "../utils/toast";
import { useReferenceUploadHandlers } from "./useReferenceUploadHandlers";

export function useReferenceImport(options = {}) {
  const importing = ref(false);
  const importTab = ref("json");
  const jsonImportData = ref("");
  const uploadResults = ref([]);
  const singleUploadResult = ref(null);
  const directoryPath = ref("");
  const directoryRecursive = ref(true);
  const directoryAutoAnalyze = ref(true);
  const directoryMaxFiles = ref(1000);
  const directoryImporting = ref(false);
  const directoryResult = ref(null);
  const linkUrls = ref("");
  const linksAutoAnalyze = ref(true);
  const linksImporting = ref(false);
  const linksResult = ref(null);

  function refreshReferences() {
    options.onReferencesChanged?.();
  }

  function refreshStats() {
    options.onStatsChanged?.();
  }

  function closeImportDialog() {
    options.closeImportDialog?.();
  }

  async function batchImportJson() {
    if (!jsonImportData.value.trim()) return;

    try {
      const items = JSON.parse(jsonImportData.value);
      if (!Array.isArray(items)) {
        showToast("数据格式错误：需要JSON数组", "error");
        return;
      }

      importing.value = true;
      const response = await axios.post("/references/batch-import", items);
      const data = referenceImportResponseData(response);

      showToast(importToastMessage(data), importToastLevel(data));

      if (data.errors && data.errors.length > 0) {
        console.warn("导入错误:", data.errors);
      }

      jsonImportData.value = "";
      closeImportDialog();
      refreshReferences();
    } catch (error) {
      console.error("批量导入失败:", error);
      if (error instanceof SyntaxError) {
        showToast("JSON格式错误，请检查语法", "error");
      } else {
        showToast(
          "导入失败: " + (error.response?.data?.detail || "未知错误"),
          "error",
        );
      }
    } finally {
      importing.value = false;
    }
  }

  const {
    handleBatchUpload,
    handleDrop,
    handleFileUpload,
    handleSingleDrop,
    handleSingleUpload,
    triggerFileUpload,
  } = useReferenceUploadHandlers({
    actionBarRef: options.actionBarRef,
    importing,
    refreshReferences,
    refreshStats,
    singleUploadResult,
    uploadResults,
  });

  async function importDirectory() {
    if (!directoryPath.value.trim()) return;

    directoryImporting.value = true;
    directoryResult.value = null;
    try {
      const response = await axios.post(
        "/references/import-directory",
        buildDirectoryImportPayload({
          directoryPath: directoryPath.value,
          recursive: directoryRecursive.value,
          autoAnalyze: directoryAutoAnalyze.value,
          maxFiles: directoryMaxFiles.value,
        }),
        { timeout: 600000 },
      );
      directoryResult.value = referenceImportResponseData(response);
      showToast(
        importToastMessage(directoryResult.value),
        importToastLevel(directoryResult.value),
      );
      refreshReferences();
      refreshStats();
    } catch (error) {
      showToast("目录导入失败: " + errorDetail(error), "error");
    } finally {
      directoryImporting.value = false;
    }
  }

  async function importLinks() {
    if (!linkUrls.value.trim()) return;

    const urls = parseLinkUrls(linkUrls.value);
    if (urls.length === 0) {
      showToast("请输入至少一个链接", "warning");
      return;
    }

    linksImporting.value = true;
    linksResult.value = null;
    try {
      const response = await axios.post(
        "/references/import-links",
        buildLinksImportPayload(urls, linksAutoAnalyze.value),
        { timeout: 600000 },
      );
      linksResult.value = referenceImportResponseData(response);
      showToast(
        importToastMessage(linksResult.value, "链接导入完成"),
        importToastLevel(linksResult.value),
      );
      refreshReferences();
      refreshStats();
    } catch (error) {
      showToast("链接导入失败: " + errorDetail(error), "error");
    } finally {
      linksImporting.value = false;
    }
  }

  return {
    importing,
    importTab,
    jsonImportData,
    uploadResults,
    singleUploadResult,
    directoryPath,
    directoryRecursive,
    directoryAutoAnalyze,
    directoryMaxFiles,
    directoryImporting,
    directoryResult,
    linkUrls,
    linksAutoAnalyze,
    linksImporting,
    linksResult,
    batchImportJson,
    triggerFileUpload,
    handleFileUpload,
    handleBatchUpload,
    handleDrop,
    handleSingleUpload,
    handleSingleDrop,
    importDirectory,
    importLinks,
  };
}
