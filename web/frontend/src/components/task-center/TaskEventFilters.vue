<template>
  <div class="timeline-controls">
    <TaskEventFilterSelect
      :model-value="filters.timeRange"
      :options="timeRangeOptions"
      aria-label="筛选事件时间范围"
      test-id="event-time-range-filter"
      @change="updateFilter('timeRange', $event)"
    />
    <TaskEventFilterSelect
      :model-value="filters.taskType"
      :options="taskTypeOptions"
      aria-label="筛选任务类型"
      test-id="event-task-type-filter"
      @change="updateFilter('taskType', $event)"
    />
    <TaskEventFilterSelect
      :model-value="filters.severity"
      :options="severityOptions"
      aria-label="筛选事件级别"
      test-id="event-severity-filter"
      @change="updateFilter('severity', $event)"
    />
    <TaskEventFilterSelect
      :model-value="filters.eventType"
      :options="eventFilterOptions"
      aria-label="筛选事件类型"
      test-id="event-type-filter"
      @change="updateFilter('eventType', $event)"
    />
    <button
      v-if="hasEventFilters"
      class="btn-gothic btn-small"
      type="button"
      aria-label="清空事件筛选"
      data-testid="clear-event-filters"
      @click="$emit('clear-filters')"
    >
      清空
    </button>
  </div>
</template>

<script setup>
import { computed } from "vue";

import { eventTypeText } from "../../utils/taskCenter";
import TaskEventFilterSelect from "./TaskEventFilterSelect.vue";

const props = defineProps({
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
});

const emit = defineEmits(["update-filter", "clear-filters"]);

const timeRangeOptions = [
  { value: "1h", label: "最近1小时" },
  { value: "24h", label: "最近24小时" },
  { value: "all", label: "全部时间" },
];

const taskTypeOptions = [
  { value: "", label: "全部任务" },
  { value: "generation", label: "生成" },
  { value: "low_score_revision_batch", label: "修订批次" },
];

const severityOptions = [
  { value: "", label: "全部级别" },
  { value: "info", label: "信息" },
  { value: "warning", label: "警告" },
  { value: "error", label: "错误" },
];

const eventFilterOptions = computed(() => [
  { value: "", label: "全部事件" },
  ...props.eventTypeOptions.map((type) => ({
    value: type,
    label: eventTypeText(type),
  })),
]);

function updateFilter(name, value) {
  emit("update-filter", { name, value });
}
</script>

<style scoped>
.timeline-controls {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
}
</style>
