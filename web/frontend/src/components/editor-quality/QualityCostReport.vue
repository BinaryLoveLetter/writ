<template>
  <div class="cost-info">
    <div class="cost-header" @click="$emit('load-cost-report')">
      <span>💰 成本报告</span>
      <span class="toggle-icon">{{ costReport ? "▼" : "▶" }}</span>
    </div>
    <div v-if="costReport" class="cost-body">
      <div class="cost-item">写作模型: {{ costReport.writing_calls }}次</div>
      <div class="cost-item">监控模型: {{ costReport.monitoring_calls }}次</div>
      <div class="cost-item">总调用: {{ costReport.total_calls }}次</div>
      <div v-if="costReport.is_dual_model" class="cost-item">双模型: ✅</div>
      <div v-else class="cost-item">双模型: ❌ (未配置监控模型)</div>
    </div>
  </div>
</template>

<script setup>
defineProps({
  costReport: {
    type: Object,
    default: null,
  },
});

defineEmits(["load-cost-report"]);
</script>

<style scoped>
.cost-info {
  margin-top: 12px;
  border: 1px solid var(--border-color, #333);
  border-radius: 4px;
  overflow: hidden;
}

.cost-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 10px;
  cursor: pointer;
  font-size: 13px;
  color: var(--text-secondary, #aaa);
}

.cost-header:hover {
  background: var(--bg-tertiary, #1a1a1a);
}

.toggle-icon {
  font-size: 10px;
}

.cost-body {
  padding: 8px 10px;
  border-top: 1px solid var(--border-color, #333);
}

.cost-item {
  font-size: 12px;
  color: var(--text-secondary, #aaa);
  padding: 2px 0;
}
</style>
