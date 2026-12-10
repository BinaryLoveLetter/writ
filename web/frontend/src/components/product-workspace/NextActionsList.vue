<template>
  <div class="next-actions" data-testid="workspace-next-actions">
    <button
      v-for="action in actions"
      :key="action.type"
      class="next-action"
      @click="$emit('run-action', action)"
    >
      <span>{{ action.label }}</span>
      <small>{{ action.description }}</small>
    </button>
  </div>
</template>

<script setup>
defineProps({
  actions: { type: Array, required: true },
});

defineEmits(["run-action"]);
</script>

<style scoped>
.next-actions {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
  margin-top: 14px;
}

.next-action {
  display: grid;
  gap: 4px;
  text-align: left;
  padding: 12px 14px;
  color: var(--paper-white);
  border: 1px solid var(--border-gold);
  border-radius: 6px;
  background: rgba(212, 168, 67, 0.06);
  cursor: pointer;
}

.next-action:hover {
  border-color: var(--gold-accent);
  background: rgba(212, 168, 67, 0.12);
}

.next-action span {
  color: var(--gold-light);
  font-weight: 700;
}

.next-action small {
  color: var(--ink-light);
  line-height: 1.4;
}

@media (max-width: 900px) {
  .next-actions {
    grid-template-columns: 1fr;
  }
}
</style>
