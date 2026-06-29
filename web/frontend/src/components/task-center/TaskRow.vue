<template>
  <div class="task-row">
    <div class="task-main">
      <TaskSummaryBlock
        :task="task"
        @open-chapter-number="$emit('open-chapter-number', $event)"
      />

      <TaskDetailPanel
        v-if="detail"
        :task-id="task.task_id"
        :task-type="task.task_type"
        :detail-summary="detailSummary"
        :detail-items="detailItems"
        :generation-events="generationEvents"
        @open-chapter-number="$emit('open-chapter-number', $event)"
      />
    </div>

    <TaskRowActions
      :task="task"
      :checkpoint="checkpoint"
      :action-loading="actionLoading"
      :detail="detail"
      :detail-loading="detailLoading"
      @toggle-detail="$emit('toggle-detail', $event)"
      @task-action="
        (action, actionTask) => $emit('task-action', action, actionTask)
      "
      @resume-checkpoint="$emit('resume-checkpoint', $event)"
    />
  </div>
</template>

<script setup>
import { computed } from "vue";
import TaskDetailPanel from "./TaskDetailPanel.vue";
import TaskRowActions from "./TaskRowActions.vue";
import TaskSummaryBlock from "./TaskSummaryBlock.vue";

const props = defineProps({
  task: {
    type: Object,
    required: true,
  },
  detail: {
    type: Object,
    default: null,
  },
  checkpoint: {
    type: Object,
    default: null,
  },
  actionLoading: {
    type: Boolean,
    default: false,
  },
  detailLoading: {
    type: Boolean,
    default: false,
  },
});

defineEmits([
  "open-chapter-number",
  "toggle-detail",
  "task-action",
  "resume-checkpoint",
]);

const detailSummary = computed(() => {
  if (!props.detail) return {};
  return (
    props.detail.detail?.summary || props.detail.detail?.event_summary || {}
  );
});

const detailItems = computed(() =>
  Array.isArray(props.detail?.detail?.items) ? props.detail.detail.items : [],
);

const generationEvents = computed(() =>
  Array.isArray(props.detail?.detail?.events) ? props.detail.detail.events : [],
);
</script>

<style scoped>
.task-row {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 16px;
  align-items: center;
  padding: 14px;
  border: 1px solid var(--border-ink);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.18);
}
@media (max-width: 760px) {
  .task-row {
    grid-template-columns: 1fr;
  }
}
</style>
