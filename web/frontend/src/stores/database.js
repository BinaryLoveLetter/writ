import { defineStore } from "pinia";
import { ref } from "vue";
import axios from "../utils/axios";
import {
  databaseBackupStrategyFromResponse,
  databaseBackupsFromResponse,
  databaseInfoFromResponse,
} from "../utils/databaseManagerView";

export const useDatabaseStore = defineStore("database", () => {
  const info = ref(null);
  const backups = ref([]);
  const backupStrategy = ref(null);
  const loading = ref(false);

  async function fetchInfo() {
    loading.value = true;
    try {
      const res = await axios.get("/database/info");
      info.value = databaseInfoFromResponse(res.data);
    } finally {
      loading.value = false;
    }
  }

  async function fetchBackups() {
    try {
      const res = await axios.get("/database/backups");
      backups.value = databaseBackupsFromResponse(res.data);
    } catch (error) {
      // eslint-disable-next-line no-console
      console.error("获取备份列表失败:", error);
      backups.value = [];
    }
  }

  async function fetchBackupStrategy() {
    const res = await axios.get("/database/backup-strategy");
    backupStrategy.value = databaseBackupStrategyFromResponse(res.data);
    return backupStrategy.value;
  }

  async function createBackup(name) {
    const res = await axios.post("/database/backup", { backup_name: name });
    try {
      await fetchBackups();
    } catch {
      /* 备份已成功，刷新失败不影响 */
    }
    return res.data;
  }

  async function restoreBackup(name) {
    return await axios.post("/database/restore", { backup_name: name });
  }

  async function deleteBackup(name) {
    await axios.delete(`/database/backup/${name}`);
    backups.value = backups.value.filter((b) => b.filename !== name);
  }

  return {
    info,
    backups,
    backupStrategy,
    loading,
    fetchInfo,
    fetchBackups,
    fetchBackupStrategy,
    createBackup,
    restoreBackup,
    deleteBackup,
  };
});
