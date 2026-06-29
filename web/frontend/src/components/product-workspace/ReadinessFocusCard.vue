<template>
  <div class="readiness-focus">
    <span class="focus-label">发布状态</span>
    <div v-if="loading" class="metric-muted">检查中...</div>
    <div
      v-else-if="readiness"
      class="readiness-metric"
      :class="{ passed: readiness.passed }"
      data-testid="workspace-readiness"
    >
      <strong>{{ readiness.score ?? 0 }}</strong>
      <span>{{ readiness.passed ? "已通过" : "未通过" }}</span>
      <small>
        {{ readiness.summary?.blockers || 0 }} 阻断 /
        {{ readiness.summary?.warnings || 0 }} 警告
      </small>
    </div>
    <div v-else class="metric-muted">暂无发布检查数据</div>
  </div>
</template>

<script setup>
defineProps({
  readiness: { type: Object, default: null },
  loading: { type: Boolean, default: false },
});
</script>

<style scoped>
.focus-label {
  color: var(--gold-light);
  font-size: 12px;
  text-transform: uppercase;
  letter-spacing: 0;
}

.readiness-focus,
.readiness-metric {
  display: grid;
  gap: 8px;
}

.readiness-metric {
  padding: 12px;
  border: 1px solid rgba(201, 64, 50, 0.35);
  border-radius: 6px;
  background: rgba(201, 64, 50, 0.08);
}

.readiness-metric.passed {
  border-color: rgba(71, 161, 111, 0.45);
  background: rgba(71, 161, 111, 0.08);
}

.readiness-metric strong {
  color: var(--gold-light);
  font-size: 28px;
}

.readiness-metric span,
.readiness-metric small,
.metric-muted {
  color: var(--ink-light);
  font-size: 12px;
}
</style>
