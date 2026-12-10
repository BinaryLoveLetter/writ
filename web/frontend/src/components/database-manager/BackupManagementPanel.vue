<template>
  <div class="backup-section">
    <div class="section-header">
      <h3 style="color: var(--cinnabar)">💾 备份管理</h3>
      <button class="btn-gothic" :disabled="creating" @click="$emit('create')">
        {{ creating ? "⏳ 创建中..." : "➕ 创建备份" }}
      </button>
    </div>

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
          <span>
            {{ backupStrategy.backup_count || 0 }} 个 /
            {{ formatSize(backupStrategy.total_backup_size || 0) }}
          </span>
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
          @click="$emit('select', backup.filename)"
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
              @click.stop="$emit('restore', backup.filename)"
            >
              🔄 恢复
            </button>
            <button
              class="btn-small btn-delete"
              title="删除"
              @click.stop="$emit('confirm-delete', backup.filename)"
            >
              🗑️ 删除
            </button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
defineProps({
  backupStrategy: {
    type: Object,
    default: null,
  },
  backups: {
    type: Array,
    default: () => [],
  },
  creating: {
    type: Boolean,
    default: false,
  },
  selectedBackup: {
    type: String,
    default: null,
  },
  formatDate: {
    type: Function,
    required: true,
  },
  formatSize: {
    type: Function,
    required: true,
  },
});

defineEmits(["confirm-delete", "create", "restore", "select"]);
</script>

<style scoped>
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

@media (max-width: 768px) {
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
