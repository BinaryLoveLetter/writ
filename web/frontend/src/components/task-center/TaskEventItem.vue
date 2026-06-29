<template>
  <div class="timeline-event" :class="event.severity">
    <span class="timeline-type" :class="event.task_type">{{
      taskTypeText(event.task_type)
    }}</span>
    <span class="timeline-event-type">{{
      eventTypeText(event.event_type)
    }}</span>
    <span v-if="event.chapter_number" class="timeline-chapter"
      >#{{ event.chapter_number }}</span
    >
    <small>{{ event.message }}</small>
    <time v-if="event.created_at">{{ formatDateTime(event.created_at) }}</time>
  </div>
</template>

<script setup>
import {
  eventTypeText,
  formatDateTime,
  taskTypeText,
} from "../../utils/taskCenter";

defineProps({
  event: {
    type: Object,
    required: true,
  },
});
</script>

<style scoped>
.timeline-event {
  display: grid;
  grid-template-columns: auto auto auto minmax(0, 1fr) auto;
  gap: 8px;
  align-items: center;
  min-height: 34px;
  padding: 6px 8px;
  color: var(--ink-light);
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.16);
  font-size: 12px;
}

.timeline-event.error {
  border-color: rgba(244, 67, 54, 0.32);
  color: #ff9b9b;
}

.timeline-event.warning {
  border-color: rgba(255, 193, 7, 0.3);
  color: #ffc107;
}

.timeline-type {
  padding: 2px 6px;
  color: var(--gold-light);
  border: 1px solid rgba(212, 168, 67, 0.28);
  border-radius: 4px;
  background: rgba(212, 168, 67, 0.08);
  white-space: nowrap;
}

.timeline-type.low_score_revision_batch {
  color: #90caf9;
  border-color: rgba(144, 202, 249, 0.28);
  background: rgba(33, 150, 243, 0.08);
}

.timeline-event-type,
.timeline-chapter {
  white-space: nowrap;
}

.timeline-event small {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.timeline-event time {
  color: rgba(224, 224, 224, 0.68);
  white-space: nowrap;
}

@media (max-width: 760px) {
  .timeline-event {
    grid-template-columns: 1fr;
    align-items: flex-start;
  }
}
</style>
