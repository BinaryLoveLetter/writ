<template>
  <div class="self-check-actions">
    <button
      v-for="action in actions"
      :key="action.type"
      type="button"
      class="self-check-action"
      :data-testid="`self-check-action-${action.type}`"
      :disabled="queueLoading"
      @click="$emit('load-queue', action.type)"
    >
      {{ action.label }} {{ action.count || 0 }}
      <small v-if="action.requires_llm">需 LLM</small>
    </button>
  </div>
</template>

<script setup>
defineProps({
  actions: { type: Array, default: () => [] },
  queueLoading: { type: Boolean, default: false },
});

defineEmits(["load-queue"]);
</script>

<style scoped>
.self-check-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.self-check-action {
  padding: 5px 8px;
  border: 1px solid var(--border-ink);
  border-radius: 12px;
  color: var(--gold-light);
  font-size: 12px;
  background: rgba(0, 0, 0, 0.16);
  cursor: pointer;
}

.self-check-action:hover {
  border-color: var(--border-gold);
  background: rgba(212, 168, 67, 0.12);
}

.self-check-action:disabled {
  opacity: 0.6;
  cursor: wait;
}

.self-check-action small {
  margin-left: 4px;
  color: #ffc107;
}
</style>
