<template>
  <div class="database-manager">
    <h2 class="title-gothic">🗄️ 数据库管理中心</h2>

    <DatabaseInfoPanel
      :db-info="dbInfo"
      :loading="loading"
      :format-size="formatSize"
    />

    <BackupManagementPanel
      :backup-strategy="backupStrategy"
      :backups="backups"
      :creating="creating"
      :format-date="formatDate"
      :format-size="formatSize"
      :selected-backup="selectedBackup"
      @confirm-delete="confirmDelete"
      @create="createBackup"
      @restore="restoreBackup"
      @select="selectBackup"
    />

    <DatabaseTransferPanel
      @open-export="showExportDialog = true"
      @open-import="showImportDialog = true"
    />

    <AutoBackupSettingsPanel
      v-model:settings="autoBackupSettings"
      @save="saveAutoBackupSettings"
    />

    <DatabaseTransferDialogs
      :delete-target="deleteTarget"
      :export-path="exportPath"
      :import-path="importPath"
      :show-delete-dialog="showDeleteDialog"
      :show-export-dialog="showExportDialog"
      :show-import-dialog="showImportDialog"
      @confirm-delete="deleteBackup"
      @confirm-export="exportDatabase"
      @confirm-import="importDatabase"
      @update:export-path="exportPath = $event"
      @update:import-path="importPath = $event"
      @update:show-delete-dialog="showDeleteDialog = $event"
      @update:show-export-dialog="showExportDialog = $event"
      @update:show-import-dialog="showImportDialog = $event"
    />
  </div>
</template>

<script setup>
import AutoBackupSettingsPanel from "../components/database-manager/AutoBackupSettingsPanel.vue";
import BackupManagementPanel from "../components/database-manager/BackupManagementPanel.vue";
import DatabaseInfoPanel from "../components/database-manager/DatabaseInfoPanel.vue";
import DatabaseTransferPanel from "../components/database-manager/DatabaseTransferPanel.vue";
import DatabaseTransferDialogs from "../components/database-manager/DatabaseTransferDialogs.vue";
import { useDatabaseManagerPage } from "../composables/useDatabaseManagerPage";

const {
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
} = useDatabaseManagerPage();
</script>

<style scoped>
.database-manager {
  animation: fadeIn 0.6s ease-in;
}
</style>
