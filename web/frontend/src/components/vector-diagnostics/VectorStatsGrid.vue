<template>
  <div class="stats-grid">
    <div class="stat-item">
      <span class="stat-label">向量总数</span>
      <strong>{{ formatNumber(diagnostics.total_vectors) }}</strong>
    </div>
    <div class="stat-item">
      <span class="stat-label">索引类型</span>
      <strong>{{ diagnostics.index_type || "未知" }}</strong>
    </div>
    <div class="stat-item">
      <span class="stat-label">Embedding 模型</span>
      <strong>{{ diagnostics.embedding_model || "未知" }}</strong>
    </div>
    <div class="stat-item">
      <span class="stat-label">模型后端</span>
      <strong>{{ diagnostics.model_backend || "未加载" }}</strong>
    </div>
    <div class="stat-item">
      <span class="stat-label">计算设备</span>
      <strong>{{ diagnostics.device || "未知" }}</strong>
      <small v-if="diagnostics.gpu_name">{{ diagnostics.gpu_name }}</small>
    </div>
    <div class="stat-item">
      <span class="stat-label">索引目录</span>
      <strong class="path-text">
        {{ diagnostics.index_dir || "data/vector_index" }}
      </strong>
    </div>
  </div>
</template>

<script setup>
import { formatNumber } from "../../utils/vectorDiagnosticsView";

defineProps({
  diagnostics: { type: Object, required: true },
});
</script>

<style scoped>
.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(180px, 1fr));
  gap: 10px;
  margin-bottom: 20px;
}

.stat-item {
  background: rgba(0, 0, 0, 0.2);
  padding: 10px 12px;
  border-radius: 4px;
  border: 1px solid var(--border-gold);
}

.stat-label {
  display: block;
  font-size: 11px;
  color: var(--ink-light);
  margin-bottom: 4px;
}

.stat-item strong {
  display: block;
  font-size: 15px;
  color: var(--paper-white);
}

.stat-item small {
  display: block;
  font-size: 11px;
  color: var(--ink-light);
  margin-top: 2px;
}

.path-text {
  font-size: 12px !important;
  word-break: break-all;
}
</style>
