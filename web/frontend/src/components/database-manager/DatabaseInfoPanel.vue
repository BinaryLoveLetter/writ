<template>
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
</template>

<script setup>
defineProps({
  dbInfo: {
    type: Object,
    default: () => ({}),
  },
  loading: {
    type: Boolean,
    default: false,
  },
  formatSize: {
    type: Function,
    required: true,
  },
});
</script>

<style scoped>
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

.loading-container {
  display: flex;
  justify-content: center;
  padding: 40px;
}

@media (max-width: 768px) {
  .info-grid {
    grid-template-columns: 1fr;
  }
}
</style>
