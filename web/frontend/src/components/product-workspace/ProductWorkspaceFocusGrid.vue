<template>
  <div class="workspace-grid">
    <NovelFocusCard
      :selected-novel-id="selectedNovelId"
      :novels="novels"
      :selected-novel="selectedNovel"
      @update:selected-novel-id="$emit('update:selectedNovelId', $event)"
      @open-novel="$emit('open-novel')"
      @open-editor="$emit('open-editor')"
      @start-generation="$emit('start-generation')"
    />

    <ReadinessFocusCard :readiness="readiness" :loading="readinessLoading" />

    <TaskFocusCard
      :active-task-count="activeTaskCount"
      :checkpoint-count="checkpointCount"
      :failed-task-count="failedTaskCount"
      :task-hint="taskHint"
    />
  </div>
</template>

<script setup>
import NovelFocusCard from "./NovelFocusCard.vue";
import ReadinessFocusCard from "./ReadinessFocusCard.vue";
import TaskFocusCard from "./TaskFocusCard.vue";

defineProps({
  activeTaskCount: { type: Number, required: true },
  checkpointCount: { type: Number, required: true },
  failedTaskCount: { type: Number, required: true },
  novels: { type: Array, required: true },
  readiness: { type: Object, default: null },
  readinessLoading: { type: Boolean, default: false },
  selectedNovel: { type: Object, default: null },
  selectedNovelId: { type: String, default: "" },
  taskHint: { type: String, required: true },
});

defineEmits([
  "update:selectedNovelId",
  "open-novel",
  "open-editor",
  "start-generation",
]);
</script>

<style scoped>
.workspace-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.4fr) minmax(180px, 0.8fr) minmax(
      220px,
      1fr
    );
  gap: 14px;
}

@media (max-width: 900px) {
  .workspace-grid {
    grid-template-columns: 1fr;
  }
}
</style>
