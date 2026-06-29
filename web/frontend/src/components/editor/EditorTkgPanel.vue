<template>
  <div class="ai-tkg">
    <div v-if="loading" class="ref-loading">⏳ 加载时序知识图谱...</div>
    <div v-else class="tkg-content">
      <div v-if="tkgStats" class="tkg-stats">
        <h4>🕸️ 时序知识图谱</h4>
        <div class="tkg-stat-grid">
          <div class="tkg-stat-item">
            <span class="tkg-stat-value">{{ tkgStats.total_nodes || 0 }}</span>
            <span class="tkg-stat-label">事件节点</span>
          </div>
          <div class="tkg-stat-item">
            <span class="tkg-stat-value">{{ tkgStats.total_edges || 0 }}</span>
            <span class="tkg-stat-label">关系边</span>
          </div>
        </div>
        <div v-if="tkgStats.type_distribution" class="tkg-type-dist">
          <div
            v-for="(count, type) in tkgStats.type_distribution"
            :key="type"
            class="tkg-type-bar"
          >
            <span class="tkg-type-label">{{ type }}</span>
            <div
              class="tkg-type-fill"
              :style="{ width: Math.min(100, count * 10) + '%' }"
            ></div>
            <span class="tkg-type-count">{{ count }}</span>
          </div>
        </div>
      </div>
      <div v-if="tkgConflicts.length > 0" class="tkg-conflicts">
        <h4>⚠️ 时序冲突 ({{ tkgConflicts.length }})</h4>
        <div
          v-for="(conflict, index) in tkgConflicts"
          :key="index"
          class="tkg-conflict-card"
          :class="'severity-' + conflict.severity"
        >
          <div class="conflict-type">{{ conflict.type }}</div>
          <div class="conflict-desc">{{ conflict.description }}</div>
          <div v-if="conflict.suggestion" class="conflict-suggestion">
            💡 {{ conflict.suggestion }}
          </div>
        </div>
      </div>
      <div v-else-if="!loading" class="tkg-no-conflicts">
        <p>✅ 未检测到时序冲突</p>
      </div>
      <div class="tkg-actions">
        <button
          class="btn-gothic btn-small"
          aria-label="提取图谱"
          @click="$emit('extract-tkg')"
        >
          🔗 提取本章图谱
        </button>
        <button
          class="btn-gothic btn-small"
          aria-label="刷新图谱"
          @click="$emit('refresh-tkg')"
        >
          🔄 刷新
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
defineProps({
  loading: { type: Boolean, default: false },
  tkgStats: { type: Object, default: null },
  tkgConflicts: { type: Array, required: true },
});

defineEmits(["extract-tkg", "refresh-tkg"]);
</script>

<style scoped>
.tkg-stat-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
  margin: 8px 0;
}

.tkg-stat-item {
  text-align: center;
  padding: 8px;
  background: var(--bg-tertiary, #1a1a1a);
  border-radius: 6px;
}

.tkg-stat-value {
  display: block;
  font-size: 20px;
  font-weight: bold;
  color: #d4a017;
}

.tkg-stat-label {
  font-size: 11px;
  color: var(--text-secondary, #aaa);
}

.tkg-type-dist {
  margin-top: 8px;
}

.tkg-type-bar {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 3px;
}

.tkg-type-label {
  font-size: 10px;
  color: var(--text-secondary, #aaa);
  width: 80px;
  text-align: right;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.tkg-type-fill {
  flex: 1;
  height: 8px;
  background: linear-gradient(90deg, #d4a017, #28a745);
  border-radius: 4px;
  max-width: 100px;
}

.tkg-type-count {
  font-size: 10px;
  color: var(--text-secondary, #aaa);
}

.tkg-conflicts {
  margin-top: 12px;
  padding-top: 8px;
  border-top: 1px solid var(--border-color, #333);
}

.tkg-conflict-card {
  padding: 8px;
  margin-bottom: 6px;
  border-radius: 6px;
  border-left: 3px solid #dc3545;
  background: rgba(220, 53, 69, 0.05);
}

.tkg-conflict-card.severity-warning {
  border-left-color: #ffc107;
  background: rgba(255, 193, 7, 0.05);
}

.tkg-conflict-card.severity-info {
  border-left-color: #17a2b8;
  background: rgba(23, 162, 184, 0.05);
}

.conflict-type {
  font-size: 10px;
  color: var(--text-secondary, #aaa);
  text-transform: uppercase;
  margin-bottom: 2px;
}

.conflict-desc {
  font-size: 12px;
  color: var(--text-primary, #ddd);
  margin-bottom: 4px;
}

.conflict-suggestion {
  font-size: 11px;
  color: var(--text-secondary, #aaa);
}

.tkg-no-conflicts {
  text-align: center;
  padding: 12px;
  color: var(--text-secondary, #aaa);
}

.tkg-actions {
  margin-top: 12px;
  display: flex;
  gap: 8px;
}

.ref-loading {
  text-align: center;
  padding: 12px;
  color: var(--ink-light);
  font-size: 12px;
}
</style>
