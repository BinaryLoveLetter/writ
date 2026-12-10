<template>
  <details v-if="events.length > 0" class="batch-events">
    <summary>事件日志 ({{ events.length }})</summary>
    <div class="event-list">
      <div
        v-for="event in eventsWithFuse"
        :key="event.id"
        class="event-item"
        :class="event.severity"
      >
        <span class="event-time">{{ formatTime(event.created_at) }}</span>
        <span class="event-type">{{ event.event_type }}</span>
        <span class="event-msg">{{ event.message }}</span>
        <div v-if="event.fuseSummary" class="event-fuse">
          <strong>熔断</strong>
          <span>{{ event.fuseSummary.reason }}</span>
          <small v-if="batchFuseSummaryText(event.fuseSummary)">
            {{ batchFuseSummaryText(event.fuseSummary) }}
          </small>
          <a
            v-if="event.fuseSummary.repair_plan_target"
            class="repair-link"
            :href="event.fuseSummary.repair_plan_target"
            target="_blank"
            rel="noreferrer"
          >
            修复计划
          </a>
        </div>
        <div
          v-if="event.repairSummary && !event.fuseSummary"
          class="event-repair"
        >
          <strong>修复</strong>
          <span>{{ event.repairSummary.reason }}</span>
          <small v-if="event.repairSummary.blocker_count">
            blocker {{ event.repairSummary.blocker_count }} 个
          </small>
          <a
            class="repair-link"
            :href="event.repairSummary.repair_plan_target"
            target="_blank"
            rel="noreferrer"
          >
            修复计划
          </a>
        </div>
      </div>
    </div>
  </details>
</template>

<script setup>
import { computed } from "vue";
import {
  batchFuseSummaryFromEvent,
  batchFuseSummaryText,
  batchRepairSummaryFromEvent,
  formatTime,
} from "../../utils/batchGenerationView";

const props = defineProps({
  events: { type: Array, required: true },
});

const eventsWithFuse = computed(() =>
  props.events.map((event) => ({
    ...event,
    fuseSummary: batchFuseSummaryFromEvent(event),
    repairSummary: batchRepairSummaryFromEvent(event),
  })),
);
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

.event-fuse,
.event-repair {
  grid-column: 1 / -1;
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  padding-top: 0.25rem;
  font-size: 0.78rem;
}

.event-fuse strong,
.event-repair strong {
  color: #ff9b9b;
}

.event-repair strong {
  color: #90caf9;
}

.event-fuse small,
.event-repair small {
  color: var(--color-muted, #888);
}

.repair-link {
  color: #90caf9;
  text-decoration: none;
}

.repair-link:hover {
  text-decoration: underline;
}
</style>
