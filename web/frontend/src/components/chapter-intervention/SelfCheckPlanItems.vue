<template>
  <div v-if="items.length" class="self-check-items">
    <button
      v-for="item in items"
      :key="item.chapter_number"
      class="self-check-item"
      data-testid="self-check-plan-item"
      @click="$emit('open-chapter', item.chapter_number)"
    >
      <strong>#{{ item.chapter_number }} {{ item.title }}</strong>
      <span>{{ selfCheckStatusText(item.status) }}</span>
      <small>{{ item.action?.label }}</small>
    </button>
  </div>
</template>

<script setup>
import { selfCheckStatusText } from "../../utils/chapterInterventionView";

defineProps({
  items: { type: Array, required: true },
});

defineEmits(["open-chapter"]);
</script>

<style scoped>
.self-check-items {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.self-check-item {
  display: grid;
  min-width: 190px;
  gap: 3px;
  padding: 8px 10px;
  text-align: left;
  border: 1px solid var(--border-ink);
  border-radius: 6px;
  color: var(--paper-white);
  background: rgba(0, 0, 0, 0.16);
  cursor: pointer;
}

.self-check-item span {
  color: #ffc107;
  font-size: 12px;
}

.self-check-item small {
  color: var(--ink-light);
  font-size: 12px;
}
</style>
