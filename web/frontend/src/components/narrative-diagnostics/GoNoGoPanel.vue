<template>
  <div
    class="go-no-go-panel"
    :class="ready ? 'ready' : 'blocked'"
    data-testid="narrative-go-no-go"
  >
    <div class="go-no-go-head">
      <div>
        <strong>{{ title }}</strong>
        <small v-if="latestSnapshot"
          >最近留痕: {{ latestSnapshot.decision }}</small
        >
      </div>
      <div class="go-no-go-actions">
        <span>{{ ready ? "GO" : "NO-GO" }}</span>
        <button
          class="btn-gothic btn-small"
          :disabled="saving"
          data-testid="narrative-save-go-no-go"
          @click="$emit('save')"
        >
          {{ saving ? "保存中..." : "保存留痕" }}
        </button>
        <button
          class="btn-gothic btn-small"
          :disabled="exporting || !latestSnapshot"
          data-testid="narrative-export-md"
          @click="$emit('export', 'md')"
        >
          MD
        </button>
        <button
          class="btn-gothic btn-small"
          :disabled="exporting || !latestSnapshot"
          data-testid="narrative-export-json"
          @click="$emit('export', 'json')"
        >
          JSON
        </button>
      </div>
    </div>
    <p
      v-if="message"
      class="snapshot-message"
      data-testid="narrative-snapshot-message"
    >
      {{ message }}
    </p>
    <div class="go-no-go-list">
      <div
        v-for="item in items"
        :key="item.code"
        class="go-no-go-item"
        :class="item.passed ? 'passed' : 'failed'"
      >
        <span>{{ item.passed ? "通过" : "待处理" }}</span>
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
  ready: { type: Boolean, default: false },
  title: { type: String, required: true },
  latestSnapshot: { type: Object, default: null },
  saving: { type: Boolean, default: false },
  exporting: { type: Boolean, default: false },
  message: { type: String, default: "" },
  items: { type: Array, required: true },
});

defineEmits(["save", "export"]);
</script>

<style scoped>
.go-no-go-panel {
  display: grid;
  gap: 10px;
  padding: 12px;
  margin-bottom: 12px;
  border-radius: 4px;
  background: rgba(0, 0, 0, 0.12);
}

.go-no-go-panel.ready {
  border: 1px solid rgba(71, 161, 111, 0.45);
}

.go-no-go-panel.blocked {
  border: 1px solid rgba(212, 168, 67, 0.35);
}

.go-no-go-head {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
}

.go-no-go-head div {
  display: grid;
  gap: 2px;
}

.go-no-go-head small {
  color: var(--ink-light);
  font-size: 12px;
}

.go-no-go-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.go-no-go-actions span {
  color: var(--gold-light);
  font-weight: 700;
  letter-spacing: 0;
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
  .go-no-go-head {
    flex-direction: column;
  }

  .go-no-go-list {
    grid-template-columns: 1fr;
  }
}
</style>
