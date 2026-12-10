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
    <div v-if="event.fuse_summary" class="timeline-fuse">
      <strong>熔断原因</strong>
      <span>{{ event.fuse_summary.reason }}</span>
      <small>{{ fuseMetaText }}</small>
      <a
        v-if="repairTarget"
        class="repair-link"
        :href="repairTarget"
        target="_blank"
        rel="noreferrer"
      >
        修复计划
      </a>
    </div>
    <div v-else-if="event.repair_summary" class="timeline-repair">
      <strong>修复</strong>
      <span>{{ event.repair_summary.reason }}</span>
      <small v-if="event.repair_summary.blocker_count">
        blocker {{ event.repair_summary.blocker_count }} 个
      </small>
      <a
        v-if="repairTarget"
        class="repair-link"
        :href="repairTarget"
        target="_blank"
        rel="noreferrer"
      >
        修复计划
      </a>
    </div>
  </div>
</template>

<script setup>
import { computed } from "vue";
import {
  eventTypeText,
  formatDateTime,
  taskTypeText,
} from "../../utils/taskCenter";

const props = defineProps({
  event: {
    type: Object,
    required: true,
  },
});

const fuseMetaText = computed(() => {
  const summary = props.event.fuse_summary;
  if (!summary) return "";
  const parts = [];
  if (summary.trigger_chapter_number) {
    parts.push(`触发章节 #${summary.trigger_chapter_number}`);
  } else if (summary.completed_chapter_count) {
    parts.push(`已完成 ${summary.completed_chapter_count} 章时触发`);
  }
  if (summary.blocker_count) {
    parts.push(`结构 blocker ${summary.blocker_count} 个`);
  }
  if (summary.cancelled_pending_items) {
    parts.push(`已取消剩余 ${summary.cancelled_pending_items} 个条目`);
  }
  return parts.join("；");
});

const repairTarget = computed(
  () =>
    props.event?.repair_summary?.repair_plan_target ||
    props.event?.fuse_summary?.repair_plan_target ||
    "",
);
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

.timeline-type.batch_generation {
  color: #ffc107;
  border-color: rgba(255, 193, 7, 0.32);
  background: rgba(255, 193, 7, 0.08);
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

.timeline-fuse,
.timeline-repair {
  grid-column: 1 / -1;
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  min-width: 0;
  padding-top: 2px;
}

.timeline-fuse strong {
  color: #ff9b9b;
}

.timeline-repair strong,
.repair-link {
  color: #90caf9;
}

.timeline-fuse span,
.timeline-fuse small,
.timeline-repair span,
.timeline-repair small {
  min-width: 0;
  overflow-wrap: anywhere;
}

.timeline-fuse small,
.timeline-repair small {
  color: rgba(224, 224, 224, 0.68);
}

.repair-link {
  text-decoration: none;
  white-space: nowrap;
}

.repair-link:hover {
  text-decoration: underline;
}

@media (max-width: 760px) {
  .timeline-event {
    grid-template-columns: 1fr;
    align-items: flex-start;
  }
}
</style>
