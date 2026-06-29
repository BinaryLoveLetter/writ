<template>
  <div
    class="shadow-prompt-panel"
    :class="latest?.ready ? 'ready' : 'blocked'"
    data-testid="narrative-shadow-prompt-panel"
  >
    <div class="shadow-prompt-head">
      <div>
        <strong>Shadow prompt audit</strong>
        <p>metadata-only; no LLM calls; generation remains disabled</p>
      </div>
      <div class="shadow-prompt-actions">
        <span>{{ latest?.decision || "not_run" }}</span>
        <button
          class="btn-gothic btn-small"
          :disabled="running"
          data-testid="narrative-run-shadow-prompt"
          @click="$emit('run')"
        >
          {{ running ? "running..." : "run audit" }}
        </button>
        <button
          class="btn-gothic btn-small"
          :disabled="exporting || !latest"
          data-testid="narrative-shadow-prompt-export-md"
          @click="$emit('export', 'md')"
        >
          MD
        </button>
        <button
          class="btn-gothic btn-small"
          :disabled="exporting || !latest"
          data-testid="narrative-shadow-prompt-export-json"
          @click="$emit('export', 'json')"
        >
          JSON
        </button>
      </div>
    </div>
    <p
      v-if="message"
      class="snapshot-message"
      data-testid="narrative-shadow-prompt-message"
    >
      {{ message }}
    </p>
    <div class="shadow-prompt-stats">
      <span>audits {{ trend.audit_count || 0 }}</span>
      <span>chapters {{ trend.chapter_count || 0 }}</span>
      <span>ratio {{ ratio }}</span>
      <span>warnings {{ latest?.summary?.warning_count || 0 }}</span>
    </div>
    <div v-if="checklist.length" class="go-no-go-list">
      <div
        v-for="item in checklist"
        :key="item.code"
        class="go-no-go-item"
        :class="item.passed ? 'passed' : 'failed'"
      >
        <span>{{ item.passed ? "pass" : "check" }}</span>
        <div>
          <strong>{{ item.label }}</strong>
          <small>{{ item.detail }}</small>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
defineProps({
  latest: { type: Object, default: null },
  trend: { type: Object, required: true },
  checklist: { type: Array, required: true },
  ratio: { type: String, required: true },
  running: { type: Boolean, default: false },
  exporting: { type: Boolean, default: false },
  message: { type: String, default: "" },
});

defineEmits(["run", "export"]);
</script>

<style scoped>
.shadow-prompt-panel {
  display: grid;
  gap: 10px;
  padding: 12px;
  margin-bottom: 12px;
  border-radius: 4px;
  background: rgba(0, 0, 0, 0.12);
}

.shadow-prompt-panel.ready {
  border: 1px solid rgba(71, 161, 111, 0.45);
}

.shadow-prompt-panel.blocked {
  border: 1px solid rgba(212, 168, 67, 0.35);
}

.shadow-prompt-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

.shadow-prompt-head p {
  margin: 4px 0 0;
  color: var(--ink-light);
  font-size: 12px;
}

.shadow-prompt-actions,
.shadow-prompt-stats {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}

.shadow-prompt-actions > span,
.shadow-prompt-stats span {
  padding: 4px 8px;
  border-radius: 4px;
  color: var(--jade-light);
  background: rgba(71, 161, 111, 0.1);
  font-size: 12px;
}

.snapshot-message {
  margin: 0;
  color: var(--jade-light);
  font-size: 12px;
}

.go-no-go-list {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
}

.go-no-go-item {
  display: flex;
  gap: 8px;
  align-items: flex-start;
  padding: 8px;
  border-radius: 4px;
  background: rgba(0, 0, 0, 0.12);
}

.go-no-go-item > span {
  flex: 0 0 auto;
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 12px;
}

.go-no-go-item.passed > span {
  color: var(--jade-light);
  background: rgba(71, 161, 111, 0.12);
}

.go-no-go-item.failed > span {
  color: var(--gold-accent);
  background: rgba(212, 168, 67, 0.12);
}

.go-no-go-item div {
  display: grid;
  gap: 2px;
}

.go-no-go-item small {
  color: var(--ink-light);
  font-size: 12px;
}

@media (max-width: 760px) {
  .shadow-prompt-head {
    flex-direction: column;
  }

  .go-no-go-list {
    grid-template-columns: 1fr;
  }
}
</style>
