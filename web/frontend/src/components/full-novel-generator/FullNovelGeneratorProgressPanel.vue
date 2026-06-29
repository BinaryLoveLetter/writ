<template>
  <GenerationTimeline :task-id="taskId" />

  <GenerationNextActionCenter
    :task-id="taskId"
    :is-generating="isGenerating"
    :completed-chapters="completedChapters"
    :failed-chapters="failedChapters"
    @start-next-batch="$emit('start-next-batch', $event)"
  />

  <GenerationBatchReviewPanel
    :task-id="taskId"
    :is-generating="isGenerating"
    :completed-chapters="completedChapters"
    :failed-chapters="failedChapters"
    @start-next-batch="$emit('start-next-batch', $event)"
  />

  <GeneratorProgress
    :current-scale-label="currentScaleLabel"
    :cancelling="cancelling"
    :is-paused="isPaused"
    :progress-percent="progressPercent"
    :completed-chapters="completedChapters"
    :failed-chapters="failedChapters"
    :total-chapters="totalChapters"
    :chapter-length="chapterLength"
    :estimated-time-remaining="estimatedTimeRemaining"
    :logs="logs"
    :next-actions="nextActions"
    :action-running="actionRunning"
    :format-time="formatTime"
    @pause="$emit('pause')"
    @continue="$emit('continue')"
    @cancel="$emit('cancel')"
    @run-action="$emit('run-action', $event)"
  />
</template>

<script setup>
import GenerationTimeline from "../GenerationTimeline.vue";
import GenerationNextActionCenter from "./GenerationNextActionCenter.vue";
import GenerationBatchReviewPanel from "./GenerationBatchReviewPanel.vue";
import GeneratorProgress from "../GeneratorProgress.vue";

defineProps({
  actionRunning: { type: Boolean, default: false },
  cancelling: { type: Boolean, default: false },
  chapterLength: { type: Number, default: 0 },
  completedChapters: { type: Number, default: 0 },
  currentScaleLabel: { type: String, default: "" },
  estimatedTimeRemaining: { type: String, default: "" },
  failedChapters: { type: Number, default: 0 },
  formatTime: { type: Function, required: true },
  isPaused: { type: Boolean, default: false },
  logs: { type: Array, default: () => [] },
  nextActions: { type: Array, default: () => [] },
  progressPercent: { type: Number, default: 0 },
  taskId: { type: String, default: "" },
  totalChapters: { type: Number, default: 0 },
});

defineEmits(["cancel", "continue", "pause", "run-action", "start-next-batch"]);
</script>
