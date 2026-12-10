<template>
  <div class="task-list">
    <TaskRow
      v-for="task in tasks"
      :key="task.task_id"
      :task="task"
      :detail="detailFor(task)"
      :checkpoint="checkpointForTask(task.task_id)"
      :action-loading="actionTaskId === task.task_id"
      :detail-loading="detailLoadingTaskId === task.task_id"
      @open-chapter-number="$emit('open-chapter-number', $event)"
      @toggle-detail="$emit('toggle-task-detail', $event)"
      @task-action="
        (action, actionTask) => $emit('post-task-action', action, actionTask)
      "
      @resume-checkpoint="$emit('resume-checkpoint', $event)"
    />
  </div>
</template>

<script setup>
import TaskRow from "./TaskRow.vue";

defineProps({
  actionTaskId: {
    type: String,
    default: "",
  },
  checkpointForTask: {
    type: Function,
    required: true,
  },
  detailFor: {
    type: Function,
    required: true,
  },
  detailLoadingTaskId: {
    type: String,
    default: "",
  },
  tasks: {
    type: Array,
    default: () => [],
  },
});

defineEmits([
  "open-chapter-number",
  "post-task-action",
  "resume-checkpoint",
  "toggle-task-detail",
]);
</script>

<style scoped>
.task-list {
  display: grid;
  gap: 12px;
}
</style>
