<template>
  <div v-if="visible" class="modal-overlay" @click.self="close" @keydown.escape="close">
    <div class="modal-content gothic-card" role="dialog" aria-modal="true" aria-label="一键生成小说">
      <div class="modal-header">
        <h2 class="cinnabar-text">🚀 一键生成小说</h2>
        <button class="close-btn" @click="close" aria-label="关闭">×</button>
      </div>

      <GeneratorConfig
        v-if="!isGenerating"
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

      <GeneratorProgress
        v-else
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
        :format-time="formatTime"
        @pause="pauseTask"
        @continue="continueTask"
        @cancel="cancelTask"
      />

      <div class="modal-footer">
        <button class="btn-gothic" @click="close" v-if="!isGenerating" aria-label="取消">取消</button>
        <button
          class="btn-gothic btn-primary"
          @click="startGeneration"
          :disabled="isGenerating || !isValid"
          v-if="!isGenerating"
          aria-label="开始生成"
        >
          🚀 开始生成
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { watch, onUnmounted } from 'vue'
import { useGenerator } from '../composables/useGenerator'
import GeneratorConfig from './GeneratorConfig.vue'
import GeneratorProgress from './GeneratorProgress.vue'

const props = defineProps({
  novelId: { type: String, required: true },
  visible: { type: Boolean, default: false }
})

const emit = defineEmits(['close', 'success'])

const {
  scalePresets,
  selectedScale,
  volumeList,
  config,
  isGenerating,
  cancelling,
  isPaused,
  progressPercent,
  completedChapters,
  failedChapters,
  estimatedTimeRemaining,
  logs,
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
} = useGenerator(() => props.novelId)

function updateVolumeTitle({ index, title }) {
  if (volumeList.value[index]) {
    volumeList.value[index].title = title
  }
}

function close() {
  cleanup()
  emit('close')
}

watch(() => props.visible, (newVal) => {
  if (newVal) {
    applyPreset('short_story')
  }
  if (!newVal) {
    reset()
  }
})

onUnmounted(() => {
  cleanup()
})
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

.modal-header h2 { margin: 0; font-size: 20px; letter-spacing: 2px; }

.close-btn {
  background: none;
  border: none;
  color: var(--ink-light);
  font-size: 32px;
  cursor: pointer;
  line-height: 1;
  transition: color 0.2s;
}
.close-btn:hover { color: var(--cinnabar); }

.modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  margin-top: 24px;
  padding-top: 16px;
  border-top: 1px solid var(--border-ink);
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
.btn-gothic:hover:not(:disabled) {
  border-color: var(--gold-accent);
  color: var(--gold-light);
  background: rgba(212, 168, 67, 0.08);
  box-shadow: 0 0 10px rgba(212, 168, 67, 0.15);
}
.btn-gothic:disabled { opacity: 0.5; cursor: not-allowed; }

.btn-primary {
  background: linear-gradient(135deg, var(--cinnabar-dark), var(--cinnabar));
  border-color: var(--cinnabar);
  color: white;
}
.btn-primary:hover:not(:disabled) {
  background: var(--cinnabar);
  box-shadow: 0 4px 16px rgba(194, 58, 43, 0.3);
}

.cinnabar-text { color: var(--cinnabar); letter-spacing: 1px; }
</style>
