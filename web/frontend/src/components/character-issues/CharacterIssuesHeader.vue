<template>
  <div class="issues-header">
    <h3 class="issues-title">⚠️ 人物一致性待处理</h3>
    <div class="issues-actions">
      <button
        class="btn-gothic btn-sm"
        data-testid="character-issues-scan"
        :disabled="loading"
        @click="$emit('scan')"
      >
        {{ loading ? "扫描中..." : "🔍 扫描问题" }}
      </button>
      <span v-if="summary" class="issues-summary">
        {{ summary.chapters_with_issues }}章有问题 /
        {{ summary.total_issues }}项
        <span v-if="summary.chapters_with_critical" class="critical-badge">
          {{ summary.chapters_with_critical }}项严重
        </span>
      </span>
    </div>
  </div>
</template>

<script setup>
defineProps({
  loading: { type: Boolean, default: false },
  summary: { type: Object, default: null },
});

defineEmits(["scan"]);
</script>

<style scoped>
.issues-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.75rem;
  margin-bottom: 1rem;
}

.issues-title {
  color: #ce93d8;
  margin: 0;
  font-size: 1.15rem;
}

.issues-actions {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.issues-summary {
  color: #aaa;
  font-size: 0.85rem;
}

.critical-badge {
  color: #ff6b6b;
  font-weight: 600;
}
</style>
