<template>
  <div class="task-event-timeline" data-testid="task-event-timeline">
    <TaskEventTimelineHeader :timeline-summary="timelineSummary" />

    <TaskEventFilters
      :filters="filters"
      :event-type-options="eventTypeOptions"
      :has-event-filters="hasEventFilters"
      @update-filter="$emit('update-filter', $event)"
      @clear-filters="$emit('clear-filters')"
    />

    <TaskEventList :events="visibleTaskEvents" />

    <TaskEventTimelineFooter
      v-if="taskEventPagination.has_more"
      :event-loading="eventLoading"
      :task-event-count="taskEventCount"
      :total-count="taskEventPagination.total_count"
      @load-more="$emit('load-more')"
    />
  </div>
</template>

<script setup>
import TaskEventFilters from "./TaskEventFilters.vue";
import TaskEventList from "./TaskEventList.vue";
import TaskEventTimelineFooter from "./TaskEventTimelineFooter.vue";
import TaskEventTimelineHeader from "./TaskEventTimelineHeader.vue";

defineProps({
  timelineSummary: {
    type: Object,
    required: true,
  },
  filters: {
    type: Object,
    required: true,
  },
  eventTypeOptions: {
    type: Array,
    default: () => [],
  },
  hasEventFilters: {
    type: Boolean,
    default: false,
  },
  visibleTaskEvents: {
    type: Array,
    default: () => [],
  },
  taskEventPagination: {
    type: Object,
    required: true,
  },
  taskEventCount: {
    type: Number,
    default: 0,
  },
  eventLoading: {
    type: Boolean,
    default: false,
  },
});

defineEmits(["update-filter", "clear-filters", "load-more"]);
</script>

<style scoped>
.task-event-timeline {
  display: grid;
  gap: 10px;
  margin-bottom: 14px;
  padding: 12px;
  border: 1px solid rgba(144, 202, 249, 0.24);
  border-radius: 6px;
  background: rgba(33, 150, 243, 0.06);
}
</style>
