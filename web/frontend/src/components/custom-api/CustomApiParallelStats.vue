<template>
  <div
    v-if="parallelInfo.enabled && parallelInfo.cost_report"
    class="parallel-stats"
  >
    <h4>📊 实时统计</h4>
    <div class="stats-grid">
      <div class="stat-item">
        <span class="stat-label">写作调用</span>
        <span class="stat-value">{{
          parallelInfo.cost_report.writing_calls || 0
        }}</span>
      </div>
      <div class="stat-item">
        <span class="stat-label">监控调用</span>
        <span class="stat-value">{{
          parallelInfo.cost_report.monitoring_calls || 0
        }}</span>
      </div>
      <div class="stat-item">
        <span class="stat-label">总调用</span>
        <span class="stat-value">{{
          parallelInfo.cost_report.total_calls || 0
        }}</span>
      </div>
      <div class="stat-item">
        <span class="stat-label">写作模型</span>
        <span class="stat-value small">{{
          parallelInfo.cost_report.writing_model || "-"
        }}</span>
      </div>
    </div>
  </div>
</template>

<script setup>
defineProps({
  parallelInfo: {
    type: Object,
    required: true,
  },
});
</script>

<style scoped>
.parallel-stats {
  margin-top: 20px;
  padding-top: 16px;
  border-top: 1px solid var(--border-ink);
}

.parallel-stats h4 {
  color: var(--gold-accent);
  margin-bottom: 10px;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
}

.stat-item {
  text-align: center;
  padding: 10px;
  background: rgba(0, 0, 0, 0.2);
  border-radius: 6px;
}

.stat-label {
  display: block;
  font-size: 11px;
  color: var(--ink-light);
  margin-bottom: 4px;
}

.stat-value {
  display: block;
  font-size: 18px;
  font-weight: 700;
  color: var(--gold-accent);
}

.stat-value.small {
  font-size: 12px;
  font-weight: 400;
  color: var(--ink-light);
  word-break: break-all;
}
</style>
