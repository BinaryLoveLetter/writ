<template>
  <div
    v-if="sections.length"
    class="section-list"
    data-testid="narrative-prompt-sections"
  >
    <div v-for="section in sections" :key="section.name" class="section-row">
      <div>
        <strong>{{ section.name }}</strong>
        <small>{{ section.source }}</small>
      </div>
      <span
        >{{ section.item_count || 0 }} 椤?/
        {{ section.estimated_tokens || 0 }} tokens</span
      >
    </div>
  </div>
</template>

<script setup>
defineProps({
  sections: { type: Array, required: true },
});
</script>

<style scoped>
.section-list {
  display: grid;
  gap: 8px;
  margin-top: 12px;
}

.section-row {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
  padding: 10px;
  border-radius: 4px;
  background: rgba(0, 0, 0, 0.12);
}

.section-row div {
  display: grid;
  gap: 2px;
}

.section-row small {
  color: var(--ink-light);
  font-size: 12px;
}

.section-row span {
  color: var(--gold-light);
  font-size: 13px;
  white-space: nowrap;
}

@media (max-width: 760px) {
  .section-row {
    flex-direction: column;
    align-items: flex-start;
  }
}
</style>
