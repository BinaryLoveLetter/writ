<template>
  <div class="threshold-block" data-testid="readiness-thresholds">
    <div class="threshold-head">
      <h4>门槛说明</h4>
      <span>{{ thresholds?.llm_calls ? "会调用 LLM" : "不调用 LLM" }}</span>
    </div>
    <div v-if="loading" class="readiness-empty">正在加载门槛...</div>
    <div v-else class="threshold-list">
      <div
        v-for="item in items"
        :key="item.name || item.issue_code"
        class="threshold-row"
      >
        <div>
          <strong>{{ item.name || item.issue_code }}</strong>
          <p>{{ item.meaning }}</p>
        </div>
        <span>{{ thresholdValue(item) }}</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { thresholdValue } from "../../utils/publishReadinessView";

defineProps({
  thresholds: { type: Object, default: null },
  items: { type: Array, required: true },
  loading: { type: Boolean, default: false },
});
</script>

<style scoped>
.threshold-block {
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid var(--border-ink);
}

.threshold-head {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
  margin-bottom: 12px;
}

.threshold-head h4 {
  margin: 0;
  color: var(--gold-accent);
  font-size: 15px;
}

.threshold-head span {
  color: var(--ink-light);
  font-size: 12px;
}

.readiness-empty {
  padding: 22px;
  color: var(--ink-light);
  text-align: center;
  border: 1px dashed var(--border-ink);
  border-radius: 6px;
}

.threshold-list {
  display: grid;
  gap: 8px;
}

.threshold-row {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 12px;
  align-items: center;
  padding: 10px 12px;
  border: 1px solid var(--border-ink);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.14);
}

.threshold-row strong {
  color: var(--paper-white);
}

.threshold-row p {
  margin: 4px 0 0 0;
  color: var(--ink-light);
  font-size: 12px;
  line-height: 1.5;
}

.threshold-row > span {
  color: var(--gold-light);
  font-size: 12px;
  white-space: nowrap;
}

@media (max-width: 760px) {
  .threshold-row {
    grid-template-columns: 1fr;
  }
}
</style>
