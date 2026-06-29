<template>
  <div v-if="events.length > 0" class="timeline-list">
    <TaskEventItem
      v-for="event in events"
      :key="
        event.id || `${event.task_type}-${event.event_type}-${event.created_at}`
      "
      :event="event"
    />
  </div>
  <div v-else class="timeline-empty">没有匹配事件</div>
</template>

<script setup>
import TaskEventItem from "./TaskEventItem.vue";

defineProps({
  events: {
    type: Array,
    default: () => [],
  },
});
</script>

<style scoped>
.timeline-list {
  display: grid;
  gap: 7px;
}

.timeline-empty {
  padding: 10px;
  color: var(--ink-light);
  text-align: center;
  border: 1px dashed rgba(144, 202, 249, 0.22);
  border-radius: 6px;
  font-size: 12px;
}
</style>
