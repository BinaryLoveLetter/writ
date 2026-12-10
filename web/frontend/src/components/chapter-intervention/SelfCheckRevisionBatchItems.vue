<template>
  <div v-if="results?.length" class="queue-result-items">
    <span
      v-for="item in results"
      :key="`${item.execution_status}-${item.chapter_number}`"
    >
      #{{ item.chapter_number }}
      {{ executionStatusText(item.execution_status) }}
      {{ item.overall_score_before ?? "-" }} →
      {{ item.overall_score_after ?? "-" }}
      <button
        v-if="
          item.revision_id &&
          item.rollback_available &&
          !batchRollbackResults[item.revision_id]
        "
        type="button"
        class="inline-action"
        :data-testid="`self-check-revision-batch-rollback-${item.chapter_number}`"
        :disabled="rollbackLoading"
        @click.stop="$emit('rollback-batch-item', item)"
      >
        回滚
      </button>
      <small
        v-else-if="item.revision_id && batchRollbackResults[item.revision_id]"
      >
        已回滚
      </small>
    </span>
  </div>
</template>

<script setup>
import { executionStatusText } from "../../utils/chapterInterventionView";

defineProps({
  results: { type: Array, default: () => [] },
  batchRollbackResults: { type: Object, required: true },
  rollbackLoading: { type: Boolean, default: false },
});

defineEmits(["rollback-batch-item"]);
</script>

<style scoped>
.queue-result-items {
  display: grid;
  gap: 3px;
}

.queue-result-items > span {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  color: var(--ink-light);
}

.inline-action {
  padding: 2px 6px;
  border: 1px solid var(--border-ink);
  border-radius: 4px;
  color: var(--gold-light);
  background: rgba(0, 0, 0, 0.18);
  cursor: pointer;
  font-size: 12px;
}

.inline-action:disabled {
  opacity: 0.6;
  cursor: wait;
}
</style>
