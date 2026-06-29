<template>
  <div
    class="operations-summary"
    :class="healthLevel"
    data-testid="workspace-operations-summary"
  >
    <div class="operations-main">
      <span class="focus-label">运营摘要</span>
      <strong>{{ summary.health?.label || healthLabel }}</strong>
      <p>{{ summary.health?.message || "当前没有必须处理的阻断项" }}</p>
    </div>
    <div class="operations-metrics">
      <div>
        <strong>{{ taskLabel }}</strong>
        <span>任务</span>
      </div>
      <div>
        <strong>{{ readinessLabel }}</strong>
        <span>发布</span>
      </div>
      <div>
        <strong>{{ semanticLabel }}</strong>
        <span>语义</span>
      </div>
      <div>
        <strong>{{ narrativeLabel }}</strong>
        <span>叙事</span>
      </div>
      <div>
        <strong>{{ goNoGoLabel }}</strong>
        <span>留痕</span>
      </div>
      <div>
        <strong>{{ shadowPromptLabel }}</strong>
        <span>Shadow</span>
      </div>
      <div>
        <strong>{{ summary.summary?.manual_action_count || 0 }}</strong>
        <span>人工项</span>
      </div>
    </div>
    <div
      v-if="actions.length"
      class="operation-actions"
      data-testid="workspace-operation-actions"
    >
      <button
        v-for="action in actions"
        :key="action.code"
        class="operation-action"
        :class="action.severity || 'info'"
        @click="$emit('run-action', action)"
      >
        <span>{{ operationActionTitle(action) }}</span>
        <small>{{ operationActionHint(action) }}</small>
      </button>
    </div>
  </div>
</template>

<script setup>
import {
  operationActionHint,
  operationActionTitle,
} from "../../utils/productWorkspaceView";

defineProps({
  summary: { type: Object, required: true },
  healthLevel: { type: String, required: true },
  healthLabel: { type: String, required: true },
  taskLabel: { type: String, required: true },
  readinessLabel: { type: String, required: true },
  semanticLabel: { type: String, required: true },
  narrativeLabel: { type: String, required: true },
  goNoGoLabel: { type: String, required: true },
  shadowPromptLabel: { type: String, required: true },
  actions: { type: Array, required: true },
});

defineEmits(["run-action"]);
</script>

<style scoped>
.operations-summary {
  display: grid;
  grid-template-columns: minmax(0, 1.1fr) minmax(320px, 1fr);
  gap: 14px;
  align-items: center;
  margin-top: 14px;
  padding: 14px;
  border: 1px solid var(--border-ink);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.16);
}

.operations-summary.error {
  border-color: rgba(244, 67, 54, 0.34);
  background: rgba(244, 67, 54, 0.07);
}

.operations-summary.warning {
  border-color: rgba(255, 193, 7, 0.32);
  background: rgba(255, 193, 7, 0.07);
}

.operations-summary.active {
  border-color: rgba(76, 175, 80, 0.28);
  background: rgba(76, 175, 80, 0.06);
}

.operations-summary.ok {
  border-color: rgba(143, 226, 143, 0.28);
  background: rgba(143, 226, 143, 0.06);
}

.operations-main {
  display: grid;
  gap: 5px;
}

.focus-label {
  color: var(--gold-light);
  font-size: 12px;
  text-transform: uppercase;
  letter-spacing: 0;
}

.operations-main strong {
  color: var(--paper-white);
  font-size: 17px;
}

.operations-main p {
  margin: 0;
  color: var(--ink-light);
  font-size: 13px;
  line-height: 1.45;
}

.operations-metrics {
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
  gap: 8px;
}

.operations-metrics div {
  display: grid;
  gap: 4px;
  padding: 8px;
  text-align: center;
  border: 1px solid rgba(212, 168, 67, 0.18);
  border-radius: 4px;
  background: rgba(0, 0, 0, 0.12);
}

.operations-metrics strong {
  color: var(--gold-light);
  font-size: 16px;
}

.operations-metrics span {
  color: var(--ink-light);
  font-size: 12px;
}

.operation-actions {
  grid-column: 1 / -1;
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 8px;
}

.operation-action {
  display: grid;
  gap: 3px;
  min-height: 52px;
  padding: 8px 10px;
  text-align: left;
  color: var(--paper-white);
  border: 1px solid var(--border-gold);
  border-radius: 6px;
  background: rgba(212, 168, 67, 0.07);
  cursor: pointer;
}

.operation-action:hover {
  border-color: var(--gold-accent);
  background: rgba(212, 168, 67, 0.13);
}

.operation-action.error {
  border-color: rgba(244, 67, 54, 0.45);
  background: rgba(244, 67, 54, 0.1);
}

.operation-action.warning {
  border-color: rgba(255, 193, 7, 0.4);
  background: rgba(255, 193, 7, 0.08);
}

.operation-action span {
  color: var(--gold-light);
  font-size: 13px;
  font-weight: 700;
}

.operation-action small {
  color: var(--ink-light);
  font-size: 12px;
  line-height: 1.35;
}

@media (max-width: 900px) {
  .operations-summary,
  .operation-actions {
    grid-template-columns: 1fr;
  }

  .operations-metrics {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
</style>
