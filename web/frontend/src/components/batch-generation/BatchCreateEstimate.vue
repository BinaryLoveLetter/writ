<template>
  <div
    class="batch-estimate"
    :class="{
      warning: needsLargeBatchConfirmation,
      blocked: createGuardrailExceeded,
    }"
    data-testid="batch-create-estimate"
  >
    <div class="estimate-grid">
      <div>
        <strong data-testid="estimate-item-count">{{
          batchCreateEstimate.item_count
        }}</strong>
        <span>作品</span>
      </div>
      <div>
        <strong data-testid="estimate-total-chapters">{{
          batchCreateEstimate.total_chapters
        }}</strong>
        <span>章节</span>
      </div>
      <div>
        <strong data-testid="estimate-words">{{
          formatNumber(batchCreateEstimate.estimated_words)
        }}</strong>
        <span>字数</span>
      </div>
      <div>
        <strong data-testid="estimate-tokens">{{
          formatNumber(batchCreateEstimate.estimated_tokens)
        }}</strong>
        <span>Token</span>
      </div>
      <div>
        <strong data-testid="estimate-calls">{{
          batchCreateEstimate.estimated_total_calls
        }}</strong>
        <span>调用</span>
      </div>
    </div>
    <div
      v-if="batchCreateEstimate.warnings?.length"
      class="estimate-warnings"
      data-testid="batch-estimate-warnings"
    >
      <div v-for="warning in batchCreateEstimate.warnings" :key="warning">
        {{ warning }}
      </div>
    </div>
    <label
      v-if="needsLargeBatchConfirmation && !createGuardrailExceeded"
      class="large-batch-confirm"
    >
      <input
        :checked="confirmLargeBatch"
        type="checkbox"
        data-testid="batch-large-confirm"
        @change="$emit('update:confirm-large-batch', $event.target.checked)"
      />
      <span>确认执行较大批次</span>
    </label>
  </div>
</template>

<script setup>
import { formatNumber } from "../../utils/batchGenerationView";

defineProps({
  batchCreateEstimate: { type: Object, required: true },
  needsLargeBatchConfirmation: { type: Boolean, default: false },
  createGuardrailExceeded: { type: Boolean, default: false },
  confirmLargeBatch: { type: Boolean, default: false },
});

defineEmits(["update:confirm-large-batch"]);
</script>

<style scoped>
.batch-estimate {
  font-size: 0.85rem;
  color: var(--color-muted, #888);
  margin-bottom: 0.75rem;
  border: 1px solid var(--color-border, #444);
  border-radius: 6px;
  padding: 0.6rem;
  background: rgba(255, 255, 255, 0.03);
}

.batch-estimate.warning {
  border-color: rgba(208, 144, 80, 0.55);
  background: rgba(208, 144, 80, 0.07);
}

.batch-estimate.blocked {
  border-color: rgba(208, 80, 80, 0.6);
  background: rgba(208, 80, 80, 0.08);
}

.estimate-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(70px, 1fr));
  gap: 0.5rem;
}

.estimate-grid div {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.estimate-grid strong {
  color: var(--color-text, #ddd);
  font-size: 1rem;
  overflow-wrap: anywhere;
}

.estimate-grid span {
  font-size: 0.72rem;
  color: var(--color-muted, #888);
}

.estimate-warnings {
  margin-top: 0.5rem;
  color: #d09050;
  line-height: 1.45;
}

.large-batch-confirm {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  margin-top: 0.5rem;
  color: var(--color-text, #ddd);
}
</style>
