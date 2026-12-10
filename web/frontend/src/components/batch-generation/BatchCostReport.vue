<template>
  <div
    v-if="report"
    class="batch-cost-report gothic-card"
    data-testid="batch-cost-report"
  >
    <h4>成本回放</h4>
    <div class="cost-grid">
      <div>
        <strong data-testid="cost-estimated-chapters">
          {{ report.estimate?.total_chapters || 0 }}
        </strong>
        <span>预计章节</span>
      </div>
      <div>
        <strong data-testid="cost-completed-chapters">
          {{ report.actual?.completed_chapters || 0 }}
        </strong>
        <span>完成章节</span>
      </div>
      <div>
        <strong data-testid="cost-failed-chapters">
          {{ report.actual?.failed_chapters || 0 }}
        </strong>
        <span>失败章节</span>
      </div>
      <div>
        <strong data-testid="cost-completion-rate">
          {{ formatPercent(report.variance?.chapter_completion_rate) }}
        </strong>
        <span>完成率</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { formatPercent } from "../../utils/batchGenerationView";

defineProps({
  report: { type: Object, default: null },
});
</script>

<style scoped>
.batch-cost-report {
  padding: 0.85rem;
}

.batch-cost-report h4 {
  margin: 0 0 0.65rem;
}

.cost-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(100px, 1fr));
  gap: 0.5rem;
}

.cost-grid div {
  border: 1px solid var(--color-border, #444);
  border-radius: 6px;
  padding: 0.55rem;
  display: flex;
  flex-direction: column;
}

.cost-grid strong {
  color: var(--color-text, #ddd);
  font-size: 1.05rem;
}

.cost-grid span {
  color: var(--color-muted, #888);
  font-size: 0.75rem;
}
</style>
