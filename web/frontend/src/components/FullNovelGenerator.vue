<template>
  <FullNovelGeneratorFrame
    :visible="visible"
    :show-progress-panel="showProgressPanel"
    :is-generating="isGenerating"
    :is-valid="isValid"
    @close="close"
    @start-generation="startGeneration"
  >
    <FullNovelGeneratorSetupPanel
      v-if="!showProgressPanel"
      :scale-presets="scalePresets"
      :selected-scale="selectedScale"
      :config="config"
      :volume-list="volumeList"
      :volume-count="volumeCount"
      :estimated-words="estimatedWords"
      :current-scale-label="currentScaleLabel"
      :estimated-time="estimatedTime"
      :estimated-cost="estimatedCost"
      :provider-preflight="providerPreflight"
      :provider-preflight-running="providerPreflightRunning"
      :generation-readiness="generationReadiness"
      :generation-readiness-running="generationReadinessRunning"
      :checkpoints="currentCheckpoints"
      :format-checkpoint-time="formatCheckpointTime"
      @select-scale="applyPreset"
      @update:config="config = $event"
      @update-volume="updateVolumeField"
      @refresh-checkpoints="fetchCheckpoints"
      @resume-checkpoint="resumeCheckpoint"
      @run-provider-preflight="runProviderPreflight"
      @run-generation-readiness="runGenerationReadiness"
      @start-segment="startSegmentedGeneration"
    />

    <FullNovelGeneratorProgressPanel
      v-if="showProgressPanel"
      :task-id="taskId"
      :current-scale-label="currentScaleLabel"
      :cancelling="cancelling"
      :is-paused="isPaused"
      :progress-percent="progressPercent"
      :completed-chapters="completedChapters"
      :failed-chapters="failedChapters"
      :total-chapters="config.total_chapters"
      :chapter-length="config.chapter_length"
      :estimated-time-remaining="estimatedTimeRemaining"
      :logs="logs"
      :next-actions="pipelineNextActions"
      :action-running="pipelineActionRunning"
      :format-time="formatTime"
      @pause="pauseTask"
      @continue="continueTask"
      @cancel="cancelTask"
      @run-action="runPipelineAction"
      @start-next-batch="startSegmentedGeneration"
    />
  </FullNovelGeneratorFrame>
</template>

<script setup>
import { computed, watch, onUnmounted, watchEffect } from "vue";
import { useGenerator } from "../composables/useGenerator";
import FullNovelGeneratorFrame from "./full-novel-generator/FullNovelGeneratorFrame.vue";
import FullNovelGeneratorProgressPanel from "./full-novel-generator/FullNovelGeneratorProgressPanel.vue";
import FullNovelGeneratorSetupPanel from "./full-novel-generator/FullNovelGeneratorSetupPanel.vue";
import {
  formatGeneratorCheckpointTime,
  updateVolumeFieldAt,
} from "../utils/generatorView";

const props = defineProps({
  novelId: { type: String, required: true },
  visible: { type: Boolean, default: false },
});

const emit = defineEmits(["close", "success"]);

const {
  scalePresets,
  selectedScale,
  volumeList,
  config,
  taskId,
  isGenerating,
  cancelling,
  isPaused,
  progressPercent,
  completedChapters,
  failedChapters,
  estimatedTimeRemaining,
  logs,
  pipelineNextActions,
  pipelineActionRunning,
  checkpoints,
  volumeCount,
  estimatedWords,
  currentScaleLabel,
  isValid,
  estimatedTime,
  estimatedCost,
  providerPreflight,
  providerPreflightRunning,
  generationReadiness,
  generationReadinessRunning,
  applyPreset,
  restorePreferences,
  rememberPreferences,
  startGeneration,
  startSegmentedGeneration,
  runProviderPreflight,
  runGenerationReadiness,
  cancelTask,
  pauseTask,
  continueTask,
  formatTime,
  cleanup,
  reset,
  fetchCheckpoints,
  resumeFromCheckpoint,
  runPipelineAction,
} = useGenerator(() => props.novelId);

const currentCheckpoints = computed(() =>
  checkpoints.value.filter(
    (checkpoint) =>
      !checkpoint.novel_id || checkpoint.novel_id === props.novelId,
  ),
);

const showProgressPanel = computed(
  () => isGenerating.value || pipelineNextActions.value.length > 0,
);

function updateVolumeField({ index, field, value }) {
  updateVolumeFieldAt(volumeList.value, index, field, value);
  rememberPreferences();
}

function formatCheckpointTime(savedAt) {
  return formatGeneratorCheckpointTime(savedAt);
}

async function resumeCheckpoint(checkpointTaskId) {
  const result = await resumeFromCheckpoint(checkpointTaskId);
  if (result) {
    emit("success", result);
  }
}

function close() {
  cleanup();
  emit("close");
}

watch(
  () => props.visible,
  (newVal) => {
    if (newVal) {
      restorePreferences();
      fetchCheckpoints();
    }
    if (!newVal) {
      reset();
    }
  },
);

watchEffect(() => {
  if (!props.visible || isGenerating.value) return;
  rememberPreferences();
});

onUnmounted(() => {
  cleanup();
});
</script>
