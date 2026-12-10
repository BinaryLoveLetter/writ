import { ref } from "vue";
import axios from "../utils/axios";
import {
  batchClassifyToastLevel,
  batchClassifyToastMessage,
  defaultDuplicateSelection,
  duplicateGroupsFromData,
  duplicateScanToastLevel,
  duplicateScanToastMessage,
  duplicateStatsFromData,
  maintenanceResponseData,
  resultMessage,
  successfulMaintenanceResponseData,
  watchFolderToastLevel,
  watchFolderToastMessage,
} from "../utils/referenceMaintenance";
import { showToast } from "../utils/toast";

export function useReferenceMaintenance(options = {}) {
  const classifying = ref(false);
  const scanningDupes = ref(false);
  const scanningWatch = ref(false);
  const watchResult = ref(null);
  const showDupeDialog = ref(false);
  const dupeGroups = ref([]);
  const dupeStats = ref(null);
  const dupeSelectedIds = ref([]);
  const showStorageDialog = ref(false);
  const migrating = ref(false);
  const migrateResult = ref(null);
  const applyingPolicy = ref(false);
  const policyResult = ref(null);

  function refreshReferences() {
    options.onReferencesChanged?.();
  }

  function refreshGenres() {
    options.onGenresChanged?.();
  }

  function refreshStorageStats() {
    options.onStorageStatsChanged?.();
  }

  async function scanWatchFolder() {
    scanningWatch.value = true;
    try {
      const response = await axios.post("/references/scan-watch-folder", null, {
        timeout: 300000,
      });
      const data = maintenanceResponseData(response.data);
      watchResult.value = data;
      if (data.imported > 0) {
        refreshReferences();
      }
      showToast(watchFolderToastMessage(data), watchFolderToastLevel(data));
    } catch (error) {
      showToast(
        "扫描失败: " + (error.response?.data?.detail || "未知错误"),
        "error",
      );
    } finally {
      scanningWatch.value = false;
    }
  }

  async function scanDuplicates() {
    scanningDupes.value = true;
    dupeSelectedIds.value = [];
    try {
      const response = await axios.get(
        "/references/scan-duplicates?similarity=0.85",
      );
      if (response.data.success) {
        const data = maintenanceResponseData(response.data);
        dupeGroups.value = duplicateGroupsFromData(data);
        dupeStats.value = duplicateStatsFromData(data);
        showDupeDialog.value = true;

        dupeSelectedIds.value = defaultDuplicateSelection(dupeGroups.value);

        showToast(
          duplicateScanToastMessage(dupeGroups.value, dupeStats.value),
          duplicateScanToastLevel(dupeGroups.value),
        );
      }
    } catch (error) {
      showToast(
        "查重扫描失败: " + (error.response?.data?.detail || "未知错误"),
        "error",
      );
    } finally {
      scanningDupes.value = false;
    }
  }

  function toggleDupeSelection(refId) {
    const index = dupeSelectedIds.value.indexOf(refId);
    if (index >= 0) {
      dupeSelectedIds.value.splice(index, 1);
    } else {
      dupeSelectedIds.value.push(refId);
    }
  }

  async function removeSelectedDupes() {
    if (dupeSelectedIds.value.length === 0) {
      showToast("请先选择要删除的重复项", "warning");
      return;
    }

    const confirmed = await options.confirm?.(
      `确定删除 ${dupeSelectedIds.value.length} 条重复参考小说？此操作不可撤销。`,
      { title: "批量删除", type: "danger", confirmText: "确认删除" },
    );
    if (!confirmed) return;

    try {
      const response = await axios.post(
        "/references/remove-duplicates",
        dupeSelectedIds.value,
      );
      const result = successfulMaintenanceResponseData(response.data);
      if (result) {
        showToast(resultMessage(result, "删除完成"), "success");
        showDupeDialog.value = false;
        refreshReferences();
      }
    } catch (error) {
      showToast(
        "删除失败: " + (error.response?.data?.detail || "未知错误"),
        "error",
      );
    }
  }

  async function batchClassify() {
    classifying.value = true;
    try {
      const { data } = await axios.post("/references/batch-classify", null, {
        timeout: 600000,
      });
      if (data.success) {
        const result = maintenanceResponseData(data);
        showToast(
          batchClassifyToastMessage(result),
          batchClassifyToastLevel(result),
        );
        refreshReferences();
        refreshGenres();
      }
    } catch (error) {
      showToast(
        "批量分类失败: " + (error.response?.data?.detail || "未知错误"),
        "error",
      );
    } finally {
      classifying.value = false;
    }
  }

  async function migrateToFiles() {
    migrating.value = true;
    migrateResult.value = null;
    try {
      const { data } = await axios.post("/references/migrate-to-files", null, {
        timeout: 600000,
      });
      if (data.success) {
        migrateResult.value = maintenanceResponseData(data);
        showToast(resultMessage(migrateResult.value, "迁移完成"), "success");
        refreshStorageStats();
      }
    } catch (error) {
      showToast(
        "迁移失败: " + (error.response?.data?.detail || "未知错误"),
        "error",
      );
    } finally {
      migrating.value = false;
    }
  }

  async function applyStoragePolicy(policy) {
    const policyNames = {
      keep: "保留全文",
      compress: "压缩存储",
      purge: "清除全文",
    };
    const confirmed = await options.confirm?.(
      `确定对所有已分析参考小说应用「${policyNames[policy]}」策略？${policy === "purge" ? "此操作不可撤销！" : ""}`,
      {
        title: "存储策略",
        type: policy === "purge" ? "danger" : "warning",
        confirmText: "确认应用",
      },
    );
    if (!confirmed) return;

    applyingPolicy.value = true;
    policyResult.value = null;
    try {
      const { data } = await axios.post(
        "/references/apply-storage-policy",
        { policy },
        { timeout: 600000 },
      );
      if (data.success) {
        policyResult.value = maintenanceResponseData(data);
        showToast(resultMessage(policyResult.value, "策略已应用"), "success");
        refreshStorageStats();
      }
    } catch (error) {
      showToast(
        "策略应用失败: " + (error.response?.data?.detail || "未知错误"),
        "error",
      );
    } finally {
      applyingPolicy.value = false;
    }
  }

  return {
    classifying,
    scanningDupes,
    scanningWatch,
    watchResult,
    showDupeDialog,
    dupeGroups,
    dupeStats,
    dupeSelectedIds,
    showStorageDialog,
    migrating,
    migrateResult,
    applyingPolicy,
    policyResult,
    scanWatchFolder,
    scanDuplicates,
    toggleDupeSelection,
    removeSelectedDupes,
    batchClassify,
    migrateToFiles,
    applyStoragePolicy,
  };
}
