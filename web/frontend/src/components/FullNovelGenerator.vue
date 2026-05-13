<template>
  <div
    v-if="visible"
    class="modal-overlay"
    @click.self="close"
    @keydown.escape="close"
  >
    <div
      class="modal-content gothic-card"
      role="dialog"
      aria-modal="true"
      aria-label="一键生成小说"
    >
      <div class="modal-header">
        <h2 class="cinnabar-text">🚀 一键生成小说</h2>
        <button class="close-btn" aria-label="关闭" @click="close">×</button>
      </div>

      <GeneratorConfig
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
        @select-scale="applyPreset"
        @update:config="config = $event"
        @update-volume="updateVolumeTitle"
      />

      <div
        v-if="!showProgressPanel && currentCheckpoints.length > 0"
        class="checkpoint-panel"
      >
        <div class="checkpoint-header">
          <h3 class="cinnabar-text">可恢复断点</h3>
          <button
            class="btn-gothic btn-small"
            aria-label="刷新断点"
            @click="fetchCheckpoints"
          >
            刷新
          </button>
        </div>
        <div class="checkpoint-list">
          <div
            v-for="checkpoint in currentCheckpoints"
            :key="checkpoint.task_id"
            class="checkpoint-item"
          >
            <div>
              <p class="checkpoint-title">任务 {{ checkpoint.task_id }}</p>
              <p class="checkpoint-meta">
                已完成 {{ checkpoint.completed_chapters }} /
                {{ checkpoint.total_chapters }} 章
                <span v-if="checkpoint.saved_at">
                  · {{ formatCheckpointTime(checkpoint.saved_at) }}</span
                >
              </p>
            </div>
            <button
              class="btn-gothic btn-small btn-primary"
              aria-label="恢复断点"
              @click="resumeCheckpoint(checkpoint.task_id)"
            >
              恢复
            </button>
          </div>
        </div>
      </div>

      <GenerationTimeline v-if="showProgressPanel" :task-id="taskId" />

      <GeneratorProgress
        v-if="showProgressPanel"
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
      />

      <div class="modal-footer">
        <button
          v-if="!showProgressPanel"
          class="btn-gothic"
          aria-label="取消"
          @click="close"
        >
          取消
        </button>
        <button
          v-if="!showProgressPanel"
          class="btn-gothic btn-primary"
          data-testid="start-full-generation"
          :disabled="isGenerating || !isValid"
          aria-label="开始生成"
          @click="startGeneration"
        >
          🚀 开始生成
        </button>
        <button
          v-if="showProgressPanel && !isGenerating"
          class="btn-gothic"
          aria-label="关闭生成结果"
          @click="close"
        >
          关闭
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, watch, onUnmounted } from "vue";
import { useGenerator } from "../composables/useGenerator";
import GeneratorConfig from "./GeneratorConfig.vue";
import GeneratorProgress from "./GeneratorProgress.vue";
import GenerationTimeline from "./GenerationTimeline.vue";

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
  applyPreset,
  startGeneration,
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

function updateVolumeTitle({ index, title }) {
  if (volumeList.value[index]) {
    volumeList.value[index].title = title;
  }
}

function formatCheckpointTime(savedAt) {
  const date = new Date(savedAt);
  if (Number.isNaN(date.getTime())) return savedAt;
  return date.toLocaleString();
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
      applyPreset("short_story");
      fetchCheckpoints();
    }
    if (!newVal) {
      reset();
    }
  },
);

onUnmounted(() => {
  cleanup();
});
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.85);
  backdrop-filter: blur(6px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 9999;
}

.modal-content {
  width: 92%;
  max-width: 800px;
  max-height: 90vh;
  overflow-y: auto;
  padding: 28px;
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
  padding-bottom: 16px;
  border-bottom: 1px solid var(--border-gold);
}

.modal-header h2 {
  margin: 0;
  font-size: 20px;
  letter-spacing: 2px;
}

.close-btn {
  background: none;
  border: none;
  color: var(--ink-light);
  font-size: 32px;
  cursor: pointer;
  line-height: 1;
  transition: color 0.2s;
}
.close-btn:hover {
  color: var(--cinnabar);
}

.modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  margin-top: 24px;
  padding-top: 16px;
  border-top: 1px solid var(--border-ink);
}

.checkpoint-panel {
  margin-top: 20px;
  padding: 16px;
  border: 1px solid var(--border-gold);
  border-radius: 6px;
  background: rgba(15, 15, 18, 0.55);
}

.checkpoint-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
}
.checkpoint-header h3 {
  margin: 0;
  font-size: 16px;
}

.checkpoint-list {
  display: grid;
  gap: 10px;
}

.checkpoint-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  padding: 12px;
  border: 1px solid var(--border-ink);
  border-radius: 4px;
  background: rgba(0, 0, 0, 0.18);
}

.checkpoint-title {
  margin: 0 0 4px 0;
  color: var(--paper-white);
  font-size: 14px;
  word-break: break-all;
}

.checkpoint-meta {
  margin: 0;
  color: var(--ink-light);
  font-size: 13px;
}

.btn-gothic {
  padding: 10px 24px;
  background: var(--bg-dark);
  border: 1px solid var(--border-gold);
  border-radius: 4px;
  color: var(--paper-white);
  cursor: pointer;
  transition: all 0.3s;
  font-family: var(--font-primary);
  font-size: 14px;
  letter-spacing: 1px;
}

.btn-small {
  padding: 7px 14px;
  font-size: 13px;
}

.btn-gothic:hover:not(:disabled) {
  border-color: var(--gold-accent);
  color: var(--gold-light);
  background: rgba(212, 168, 67, 0.08);
  box-shadow: 0 0 10px rgba(212, 168, 67, 0.15);
}
.btn-gothic:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.btn-primary {
  background: linear-gradient(135deg, var(--cinnabar-dark), var(--cinnabar));
  border-color: var(--cinnabar);
  color: white;
}
.btn-primary:hover:not(:disabled) {
  background: var(--cinnabar);
  box-shadow: 0 4px 16px rgba(194, 58, 43, 0.3);
}

.cinnabar-text {
  color: var(--cinnabar);
  letter-spacing: 1px;
}
</style>
