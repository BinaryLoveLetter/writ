<template>
  <div class="database-manager">
    <h2 class="title-gothic">🗄️ 数据库管理中心</h2>

    <!-- 数据库信息面板 -->
    <div class="info-panel gothic-card">
      <h3 style="color: var(--cinnabar); margin-bottom: 20px">📊 数据库信息</h3>

      <div v-if="loading" class="loading-container">
        <div class="loading-gothic"></div>
      </div>

      <div v-else class="info-grid">
        <div class="info-item">
          <div class="info-icon">📁</div>
          <div class="info-content">
            <div class="info-label">数据库路径</div>
            <div class="info-value">{{ dbInfo.db_path }}</div>
          </div>
        </div>

        <div class="info-item">
          <div class="info-icon">💾</div>
          <div class="info-content">
            <div class="info-label">数据库大小</div>
            <div class="info-value">{{ formatSize(dbInfo.db_size) }}</div>
          </div>
        </div>

        <div class="info-item">
          <div class="info-icon">📋</div>
          <div class="info-content">
            <div class="info-label">表数量</div>
            <div class="info-value">{{ dbInfo.table_count }} 个</div>
          </div>
        </div>

        <div class="info-item">
          <div class="info-icon">💿</div>
          <div class="info-content">
            <div class="info-label">备份数量</div>
            <div class="info-value">{{ dbInfo.backup_count }} 个</div>
          </div>
        </div>
      </div>

      <div v-if="dbInfo.tables" class="table-list">
        <h4 style="color: var(--ink-light); margin: 20px 0 10px">数据表列表</h4>
        <div class="table-tags">
          <span v-for="table in dbInfo.tables" :key="table" class="table-tag">
            {{ table }}
          </span>
        </div>
      </div>
    </div>

    <!-- 备份管理区域 -->
    <div class="backup-section">
      <div class="section-header">
        <h3 style="color: var(--cinnabar)">💾 备份管理</h3>
        <button class="btn-gothic" :disabled="creating" @click="createBackup">
          {{ creating ? "⏳ 创建中..." : "➕ 创建备份" }}
        </button>
      </div>

      <!-- 备份列表 -->
      <div class="backup-list gothic-card">
        <div
          v-if="backupStrategy"
          class="backup-strategy"
          data-testid="backup-strategy"
        >
          <div>
            <strong>恢复保护</strong>
            <span>{{
              backupStrategy.restore_protection?.enabled
                ? "恢复前自动二次备份"
                : "未启用"
            }}</span>
          </div>
          <div>
            <strong>备份目录</strong>
            <span>{{ backupStrategy.backup_dir }}</span>
          </div>
          <div>
            <strong>备份总量</strong>
            <span
              >{{ backupStrategy.backup_count || 0 }} 个 /
              {{ formatSize(backupStrategy.total_backup_size || 0) }}</span
            >
          </div>
          <div v-if="backupStrategy.latest_backup">
            <strong>最近备份</strong>
            <span>{{ backupStrategy.latest_backup.filename }}</span>
          </div>
        </div>

        <div v-if="backups.length === 0" class="empty-state">
          <p>暂无备份，点击上方按钮创建第一个备份</p>
        </div>

        <div v-else class="backup-items">
          <div
            v-for="backup in backups"
            :key="backup.filename"
            class="backup-item"
            :class="{ selected: selectedBackup === backup.filename }"
            @click="selectBackup(backup.filename)"
          >
            <div class="backup-info">
              <div class="backup-name">{{ backup.filename }}</div>
              <div class="backup-meta">
                <span>📅 {{ formatDate(backup.created_at) }}</span>
                <span>💾 {{ formatSize(backup.size) }}</span>
              </div>
            </div>

            <div class="backup-actions">
              <button
                class="btn-small"
                title="恢复"
                @click.stop="restoreBackup(backup.filename)"
              >
                🔄 恢复
              </button>
              <button
                class="btn-small btn-delete"
                title="删除"
                @click.stop="confirmDelete(backup.filename)"
              >
                🗑️ 删除
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 导入导出区域 -->
    <div class="import-export-section">
      <h3 style="color: var(--cinnabar); margin-bottom: 20px">📤 导入导出</h3>

      <div class="action-cards">
        <div class="action-card gothic-card" @click="showExportDialog = true">
          <div class="card-icon">📤</div>
          <h4>导出数据库</h4>
          <p>将数据库导出到指定位置</p>
        </div>

        <div class="action-card gothic-card" @click="showImportDialog = true">
          <div class="card-icon">📥</div>
          <h4>导入数据库</h4>
          <p>从外部文件导入数据库</p>
        </div>
      </div>
    </div>

    <!-- 自动备份设置 -->
    <div class="auto-backup-settings gothic-card">
      <h3 style="color: var(--cinnabar); margin-bottom: 20px">
        ⚙️ 自动备份设置
      </h3>

      <div class="settings-form">
        <div class="form-group">
          <label>
            <input v-model="autoBackupSettings.enabled" type="checkbox" />
            启用自动备份
          </label>
        </div>

        <div v-if="autoBackupSettings.enabled" class="form-group">
          <label>备份频率</label>
          <select v-model="autoBackupSettings.frequency" class="input-gothic">
            <option value="daily">每天</option>
            <option value="weekly">每周</option>
            <option value="monthly">每月</option>
          </select>
        </div>

        <div v-if="autoBackupSettings.enabled" class="form-group">
          <label>备份时间</label>
          <input
            v-model="autoBackupSettings.time"
            type="time"
            class="input-gothic"
          />
        </div>

        <div v-if="autoBackupSettings.enabled" class="form-group">
          <label>保留策略</label>
          <select
            v-model.number="autoBackupSettings.retention_days"
            class="input-gothic"
          >
            <option :value="7">保留7天</option>
            <option :value="30">保留30天</option>
            <option :value="90">保留90天</option>
            <option :value="365">保留1年</option>
          </select>
        </div>

        <button class="btn-gothic" @click="saveAutoBackupSettings">
          💾 保存设置
        </button>
      </div>
    </div>

    <!-- 导出对话框 -->
    <div
      v-if="showExportDialog"
      class="modal-overlay"
      @click.self="showExportDialog = false"
      @keydown.escape="showExportDialog = false"
    >
      <div
        class="modal-content gothic-card"
        role="dialog"
        aria-modal="true"
        aria-label="导出数据库"
      >
        <h3>📤 导出数据库</h3>
        <div class="form-group">
          <label>导出路径（留空则导出到当前目录）</label>
          <input
            v-model="exportPath"
            class="input-gothic"
            placeholder="例如: D:/exports/my_novel.db"
          />
        </div>
        <div class="modal-actions">
          <button class="btn-gothic" @click="exportDatabase">确认导出</button>
          <button
            class="btn-gothic btn-cancel"
            @click="showExportDialog = false"
          >
            取消
          </button>
        </div>
      </div>
    </div>

    <!-- 导入对话框 -->
    <div
      v-if="showImportDialog"
      class="modal-overlay"
      @click.self="showImportDialog = false"
      @keydown.escape="showImportDialog = false"
    >
      <div
        class="modal-content gothic-card"
        role="dialog"
        aria-modal="true"
        aria-label="导入数据库"
      >
        <h3>📥 导入数据库</h3>
        <div class="form-group">
          <label>源文件路径</label>
          <input
            v-model="importPath"
            class="input-gothic"
            placeholder="例如: D:/imports/other.db"
          />
        </div>
        <p class="warning-text">⚠️ 导入前会自动备份当前数据库</p>
        <div class="modal-actions">
          <button class="btn-gothic" @click="importDatabase">确认导入</button>
          <button
            class="btn-gothic btn-cancel"
            @click="showImportDialog = false"
          >
            取消
          </button>
        </div>
      </div>
    </div>

    <!-- 删除确认对话框 -->
    <div
      v-if="showDeleteDialog"
      class="modal-overlay"
      @click.self="showDeleteDialog = false"
      @keydown.escape="showDeleteDialog = false"
    >
      <div
        class="modal-content gothic-card"
        role="dialog"
        aria-modal="true"
        aria-label="确认删除"
      >
        <h3>⚠️ 确认删除</h3>
        <p>确定要删除备份 "{{ deleteTarget }}" 吗？此操作不可恢复！</p>
        <div class="modal-actions">
          <button class="btn-gothic btn-delete" @click="deleteBackup">
            确认删除
          </button>
          <button
            class="btn-gothic btn-cancel"
            @click="showDeleteDialog = false"
          >
            取消
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from "vue";
import axios from "../utils/axios";
import { useDatabaseStore } from "../stores/database";
import { formatDate } from "../utils/constants";

import { showToast } from "../utils/toast";
import { useConfirm } from "../composables/useConfirm";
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
    const response = await axios.post("/database/export", {
      target_path: exportPath.value || undefined,
    });

    if (response.data.success) {
      showToast(
        `导出成功: ${response.data.data?.export_path || response.data.export_path}`,
        "success",
      );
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
    const response = await axios.post("/database/import", {
      source_path: importPath.value,
    });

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
      autoBackupSettings.value = response.data.data;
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

function formatSize(bytes) {
  if (!bytes || bytes <= 0) return "0 B";
  const k = 1024;
  const sizes = ["B", "KB", "MB", "GB"];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return Math.round((bytes / Math.pow(k, i)) * 100) / 100 + " " + sizes[i];
}
</script>

<style scoped>
.database-manager {
  animation: fadeIn 0.6s ease-in;
}

.info-panel {
  margin-bottom: 30px;
}

.info-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
  gap: 15px;
}

.info-item {
  display: flex;
  align-items: center;
  gap: 15px;
  padding: 15px;
  background: var(--bg-tertiary);
  border: 1px solid var(--border-shadow);
  border-radius: 8px;
  transition: all 0.3s;
}

.info-item:hover {
  border-color: var(--border-cinnabar);
  transform: translateY(-2px);
}

.info-icon {
  font-size: 32px;
}

.info-content {
  flex: 1;
}

.info-label {
  color: var(--ink-medium);
  font-size: 12px;
  margin-bottom: 5px;
}

.info-value {
  color: var(--paper-white);
  font-size: 16px;
  font-weight: bold;
}

.table-list {
  margin-top: 20px;
}

.table-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.table-tag {
  padding: 6px 12px;
  background: rgba(184, 50, 40, 0.15);
  border: 1px solid var(--border-cinnabar);
  border-radius: 12px;
  font-size: 12px;
  color: var(--ink-light);
}

.backup-section {
  margin-bottom: 30px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 15px;
}

.backup-list {
  min-height: 200px;
}

.backup-strategy {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 10px;
  margin-bottom: 16px;
  padding: 12px;
  border: 1px solid rgba(212, 168, 67, 0.24);
  border-radius: 6px;
  background: rgba(212, 168, 67, 0.06);
}

.backup-strategy div {
  display: grid;
  gap: 4px;
  min-width: 0;
}

.backup-strategy strong {
  color: var(--gold-light);
  font-size: 12px;
}

.backup-strategy span {
  color: var(--ink-light);
  font-size: 12px;
  overflow-wrap: anywhere;
}

.empty-state {
  text-align: center;
  padding: 40px;
  color: var(--ink-medium);
}

.backup-items {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.backup-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 15px;
  background: var(--bg-tertiary);
  border: 2px solid var(--border-shadow);
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.3s;
}

.backup-item:hover {
  border-color: var(--border-cinnabar);
  background: var(--bg-secondary);
}

.backup-item.selected {
  border-color: var(--cinnabar);
  background: rgba(184, 50, 40, 0.1);
}

.backup-info {
  flex: 1;
}

.backup-name {
  color: var(--paper-white);
  font-size: 14px;
  font-weight: bold;
  margin-bottom: 5px;
}

.backup-meta {
  display: flex;
  gap: 15px;
  color: var(--ink-medium);
  font-size: 12px;
}

.backup-actions {
  display: flex;
  gap: 8px;
}

.import-export-section {
  margin-bottom: 30px;
}

.action-cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 15px;
}

.action-card {
  text-align: center;
  padding: 30px 20px;
  cursor: pointer;
  transition: all 0.3s;
}

.action-card:hover {
  transform: translateY(-5px);
  border-color: var(--cinnabar);
  box-shadow: var(--shadow-cinnabar);
}

.card-icon {
  font-size: 48px;
  margin-bottom: 15px;
}

.action-card h4 {
  color: var(--paper-white);
  margin-bottom: 10px;
}

.action-card p {
  color: var(--ink-medium);
  font-size: 13px;
}

.auto-backup-settings {
  margin-bottom: 30px;
}

.settings-form {
  max-width: 600px;
}

.form-group {
  margin-bottom: 20px;
}

.form-group label {
  display: block;
  color: var(--ink-light);
  margin-bottom: 8px;
  font-size: 14px;
}

.form-group input[type="checkbox"] {
  margin-right: 8px;
}

.warning-text {
  color: var(--cinnabar);
  font-size: 13px;
  margin: 15px 0;
}

.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.8);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.modal-content {
  max-width: 500px;
  width: 90%;
  padding: 30px;
}

.modal-content h3 {
  color: var(--cinnabar);
  margin-bottom: 20px;
}

.modal-actions {
  display: flex;
  gap: 10px;
  justify-content: flex-end;
  margin-top: 20px;
}

.btn-cancel {
  background: var(--bg-tertiary);
  border-color: var(--border-shadow);
}

.btn-cancel:hover {
  background: var(--bg-secondary);
}

.loading-container {
  display: flex;
  justify-content: center;
  padding: 40px;
}

@media (max-width: 768px) {
  .info-grid {
    grid-template-columns: 1fr;
  }

  .action-cards {
    grid-template-columns: 1fr;
  }

  .backup-item {
    flex-direction: column;
    align-items: flex-start;
    gap: 10px;
  }

  .backup-actions {
    width: 100%;
    justify-content: flex-end;
  }
}
</style>
