<template>
  <div
    v-if="summary"
    class="readiness-summary gothic-card"
    data-testid="batch-readiness-summary"
  >
    <h4>发布就绪汇总</h4>
    <div class="readiness-stats">
      <div class="readiness-stat">
        <strong data-testid="summary-publishable">{{
          summary.publishable
        }}</strong>
        <span>可发布</span>
      </div>
      <div class="readiness-stat warning">
        <strong data-testid="summary-warnings">{{
          summary.with_warnings
        }}</strong>
        <span>有 Warning</span>
      </div>
      <div class="readiness-stat blocker">
        <strong data-testid="summary-blockers">{{
          summary.with_blockers
        }}</strong>
        <span>有 Blocker</span>
      </div>
      <div class="readiness-stat failed">
        <strong data-testid="summary-failed">{{ summary.failed }}</strong>
        <span>失败</span>
      </div>
      <div v-if="summary.average_score !== null" class="readiness-stat">
        <strong data-testid="summary-avg-score">{{
          summary.average_score
        }}</strong>
        <span>平均分</span>
      </div>
    </div>
    <div
      v-if="summary.next_actions && summary.next_actions.length > 0"
      class="readiness-actions"
    >
      <h5>下一步操作</h5>
      <div class="action-buttons">
        <button
          v-for="action in summary.next_actions"
          :key="action.action"
          class="btn-gothic btn-small"
          :data-testid="'action-' + action.action"
          @click="$emit('action', action)"
        >
          {{ action.label }}
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
defineProps({
  summary: { type: Object, default: null },
});

defineEmits(["action"]);
</script>

<style scoped>
.readiness-summary {
  padding: 0.85rem;
}

.readiness-summary h4 {
  margin: 0 0 0.65rem;
}

.readiness-stats {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(86px, 1fr));
  gap: 0.5rem;
}

.readiness-stat {
  border: 1px solid var(--color-border, #444);
  border-radius: 6px;
  padding: 0.55rem;
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
}

.readiness-stat strong {
  font-size: 1.1rem;
  color: var(--color-text, #ddd);
}

.readiness-stat span {
  color: var(--color-muted, #888);
  font-size: 0.75rem;
}

.readiness-stat.warning {
  border-color: rgba(208, 144, 80, 0.5);
}

.readiness-stat.warning strong {
  color: #d09050;
}

.readiness-stat.blocker,
.readiness-stat.failed {
  border-color: rgba(208, 80, 80, 0.5);
}

.readiness-stat.blocker strong,
.readiness-stat.failed strong {
  color: #d05050;
}

.readiness-actions {
  margin-top: 0.75rem;
}

.readiness-actions h5 {
  margin: 0 0 0.4rem;
  color: var(--color-muted, #888);
}

.action-buttons {
  display: flex;
  gap: 0.5rem;
  flex-wrap: wrap;
}
</style>
