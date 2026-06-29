<template>
  <div
    v-if="executionResult"
    class="queue-result"
    data-testid="self-check-queue-result"
  >
    <strong>执行结果</strong>
    <span>
      {{ executionResult.summary?.completed_count || 0 }} 完成 /
      {{ executionResult.summary?.failed_count || 0 }} 失败 /
      {{ executionResult.summary?.skipped_count || 0 }} 跳过
    </span>
    <div v-if="executionResult.results?.length" class="queue-result-items">
      <span
        v-for="item in executionResult.results"
        :key="`${item.execution_status}-${item.chapter_number}`"
      >
        #{{ item.chapter_number }}
        {{ executionStatusText(item.execution_status) }}
        {{ item.overall_rating || item.reason || "" }}
      </span>
    </div>
  </div>
</template>

<script setup>
import { executionStatusText } from "../../utils/chapterInterventionView";

defineProps({
  executionResult: { type: Object, default: null },
});
</script>

<style scoped>
.queue-result {
  display: grid;
  gap: 5px;
  padding: 8px 10px;
  border: 1px solid rgba(76, 175, 80, 0.45);
  border-radius: 6px;
  color: var(--paper-white);
  background: rgba(76, 175, 80, 0.12);
  font-size: 12px;
}

.queue-result span {
  color: var(--ink-light);
}

.queue-result-items {
  display: grid;
  gap: 3px;
}
</style>
