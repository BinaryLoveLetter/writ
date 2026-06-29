<template>
  <details v-if="events.length > 0" class="batch-events">
    <summary>事件日志 ({{ events.length }})</summary>
    <div class="event-list">
      <div
        v-for="event in events"
        :key="event.id"
        class="event-item"
        :class="event.severity"
      >
        <span class="event-time">{{ formatTime(event.created_at) }}</span>
        <span class="event-type">{{ event.event_type }}</span>
        <span class="event-msg">{{ event.message }}</span>
      </div>
    </div>
  </details>
</template>

<script setup>
import { formatTime } from "../../utils/batchGenerationView";

defineProps({
  events: { type: Array, required: true },
});
</script>

<style scoped>
.batch-events {
  font-size: 0.85rem;
}

.batch-events summary {
  cursor: pointer;
  color: var(--color-muted, #888);
}

.event-list {
  margin-top: 0.5rem;
  display: flex;
  flex-direction: column;
  gap: 0.3rem;
}

.event-item {
  display: grid;
  grid-template-columns: 90px 120px 1fr;
  gap: 0.5rem;
  padding: 0.35rem 0.5rem;
  border-radius: 4px;
  background: rgba(255, 255, 255, 0.03);
}

.event-item.error {
  background: rgba(208, 80, 80, 0.08);
  color: #d09090;
}

.event-item.warning {
  background: rgba(208, 144, 80, 0.08);
  color: #d0a050;
}

.event-time {
  color: var(--color-muted, #888);
}

.event-type {
  font-weight: 600;
}

.event-msg {
  min-width: 0;
  overflow-wrap: anywhere;
}
</style>
