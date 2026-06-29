/* eslint-disable no-console */
import { computed, onMounted, ref } from "vue";
import { useDatabaseStore } from "../stores/database";
import { formatDate } from "../utils/constants";
import {
  autoBackupSettingsFromResponse,
  exportDatabasePayload,
  exportDatabaseToastMessage,
  formatDatabaseSize as formatSize,
  importDatabasePayload,
} from "../utils/databaseManagerView";
import axios from "../utils/axios";
import { showToast } from "../utils/toast";
import { useConfirm } from "./useConfirm";

export function useDatabaseManagerPage() {
  const databaseStore = useDatabaseStore();
  const { confirm } = useConfirm();

  const loading = computed(() => databaseStore.loading);
  const creating = ref(false);
  const dbInfo = computed(() => databaseStore.info || {});
  const backups = computed(() => databaseStore.backups);
  const backupStrategy = computed(() => databaseStore.backupStrategy);
  const selectedBackup = ref(null);

  const showExportDialog = ref(false);
  const showImportDialog = ref(false);
  const showDeleteDialog = ref(false);
  const exportPath = ref("");
  const importPath = ref("");
  const deleteTarget = ref("");

  const autoBackupSettings = ref({
    enabled: false,
    frequency: "daily",
    time: "02:00",
    retention_days: 30,
  });

  onMounted(() => {
    databaseStore.fetchInfo();
    databaseStore.fetchBackups();
    databaseStore.fetchBackupStrategy();
    loadAutoBackupSettings();
  });

  async function createBackup() {
    creating.value = true;
    try {
      await databaseStore.createBackup("");
      showToast("备份创建成功", "success");
      await databaseStore.fetchInfo();
      await databaseStore.fetchBackupStrategy();
    } catch (error) {
      console.error("创建备份失败:", error);
      showToast("创建备份失败", "error");
    } finally {
      creating.value = false;
    }
  }

  function selectBackup(filename) {
    selectedBackup.value = filename;
  }

  async function restoreBackup(filename) {
    const ok = await confirm(
      `确定要从备份 "${filename}" 恢复吗？当前数据库将被备份。`,
      { title: "恢复备份", type: "warning" },
    );
    if (!ok) {
      return;
    }

    try {
      const response = await databaseStore.restoreBackup(filename);

      if (response.data?.success) {
        showToast("数据库恢复成功", "success");
        await databaseStore.fetchInfo();
        await databaseStore.fetchBackups();
        await databaseStore.fetchBackupStrategy();
      }
    } catch (error) {
      console.error("恢复失败:", error);
      showToast(
        "恢复失败: " +
          (error.response?.data?.detail || error.message || "未知错误"),
        "error",
      );
    }
  }

  function confirmDelete(filename) {
    deleteTarget.value = filename;
    showDeleteDialog.value = true;
  }

  async function deleteBackup() {
    try {
      await databaseStore.deleteBackup(deleteTarget.value);
      showToast("备份已删除", "success");
      showDeleteDialog.value = false;
      deleteTarget.value = "";
      await databaseStore.fetchBackups();
      await databaseStore.fetchInfo();
      await databaseStore.fetchBackupStrategy();
    } catch (error) {
      console.error("删除失败:", error);
      showToast(
        "删除失败: " + (error.response?.data?.detail || error.message),
        "error",
      );
    }
  }

  async function exportDatabase() {
    try {
      const response = await axios.post(
        "/database/export",
        exportDatabasePayload(exportPath.value),
      );

      if (response.data.success) {
        showToast(exportDatabaseToastMessage(response.data), "success");
        showExportDialog.value = false;
        exportPath.value = "";
      }
    } catch (error) {
      console.error("导出失败:", error);
      showToast("导出失败", "error");
    }
  }

  async function importDatabase() {
    if (!importPath.value) {
      showToast("请输入源文件路径", "warning");
      return;
    }

    const ok = await confirm("导入前会自动备份当前数据库，确定要继续吗？", {
      title: "导入数据库",
      type: "warning",
    });
    if (!ok) {
      return;
    }

    try {
      const response = await axios.post(
        "/database/import",
        importDatabasePayload(importPath.value),
      );

      if (response.data.success) {
        showToast("导入成功", "success");
        showImportDialog.value = false;
        importPath.value = "";
        await databaseStore.fetchInfo();
        await databaseStore.fetchBackups();
        await databaseStore.fetchBackupStrategy();
      }
    } catch (error) {
      console.error("导入失败:", error);
      showToast(
        "导入失败: " +
          (error.response?.data?.detail || error.message || "未知错误"),
        "error",
      );
    }
  }

  async function loadAutoBackupSettings() {
    try {
      const response = await axios.get("/database/auto-backup/settings");
      if (response.data.success) {
        autoBackupSettings.value = autoBackupSettingsFromResponse(
          response.data,
          autoBackupSettings.value,
        );
      }
    } catch (error) {
      console.error("加载自动备份设置失败:", error);
    }
  }

  async function saveAutoBackupSettings() {
    try {
      const response = await axios.post(
        "/database/auto-backup/settings",
        autoBackupSettings.value,
      );

      if (response.data.success) {
        showToast("自动备份设置已保存", "success");
      }
    } catch (error) {
      console.error("保存设置失败:", error);
      showToast("保存设置失败", "error");
    }
  }

  return {
    autoBackupSettings,
    backups,
    backupStrategy,
    confirmDelete,
    createBackup,
    creating,
    dbInfo,
    deleteBackup,
    deleteTarget,
    exportDatabase,
    exportPath,
    formatDate,
    formatSize,
    importDatabase,
    importPath,
    loading,
    restoreBackup,
    saveAutoBackupSettings,
    selectBackup,
    selectedBackup,
    showDeleteDialog,
    showExportDialog,
    showImportDialog,
  };
}
