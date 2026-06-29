<template>
  <div class="progress-section">
    <div class="progress-header">
      <h3 class="cinnabar-text">生成进度 - {{ currentScaleLabel }}</h3>
      <div class="progress-actions">
        <button
          v-if="isPaused"
          class="btn-control btn-continue"
          :disabled="cancelling"
          aria-label="继续生成"
          @click="$emit('continue')"
        >
          ▶️ 继续
        </button>
        <button
          v-else
          class="btn-control"
          :disabled="cancelling"
          aria-label="暂停生成"
          @click="$emit('pause')"
        >
          ⏸️ 暂停
        </button>
        <button
          class="btn-control btn-cancel"
          :disabled="cancelling"
          aria-label="取消生成"
          @click="$emit('cancel')"
        >
          {{ cancelling ? "取消中..." : "❌ 取消" }}
        </button>
      </div>
    </div>

    <div class="progress-bar-container">
      <div class="progress-bar" :style="{ width: progressPercent + '%' }"></div>
      <span class="progress-text">{{ progressPercent.toFixed(1) }}%</span>
    </div>

    <div class="progress-details">
      <p>✅ 已完成：{{ completedChapters }} / {{ totalChapters }} 章</p>
      <p>
        📝 已生成：{{
          ((completedChapters * chapterLength) / 10000).toFixed(1)
        }}
        万字
      </p>
      <p v-if="failedChapters > 0" class="error-text">
        ❌ 失败：{{ failedChapters }} 章
      </p>
      <p v-if="estimatedTimeRemaining">
        ⏱️ 预计剩余：{{ formatTime(estimatedTimeRemaining) }}
      </p>
    </div>

    <PipelineNextActions
      :actions="nextActions"
      :action-running="actionRunning"
      @run-action="$emit('run-action', $event)"
    />

    <div class="progress-log">
      <h4>生成日志</h4>
      <div ref="logContainer" class="log-content">
        <p v-for="(log, index) in logs" :key="index" :class="log.type">
          {{ log.message }}
        </p>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, watch, nextTick } from "vue";
import PipelineNextActions from "./generator-progress/PipelineNextActions.vue";

const props = defineProps({
  currentScaleLabel: { type: String, default: "" },
  cancelling: { type: Boolean, default: false },
  isPaused: { type: Boolean, default: false },
  progressPercent: { type: Number, default: 0 },
  completedChapters: { type: Number, default: 0 },
  failedChapters: { type: Number, default: 0 },
  totalChapters: { type: Number, default: 0 },
  chapterLength: { type: Number, default: 3000 },
  estimatedTimeRemaining: { type: Number, default: null },
  logs: { type: Array, default: () => [] },
  nextActions: { type: Array, default: () => [] },
  actionRunning: { type: String, default: "" },
  formatTime: { type: Function, required: true },
});

defineEmits(["pause", "continue", "cancel", "run-action"]);

const logContainer = ref(null);

watch(
  () => props.logs.length,
  () => {
    nextTick(() => {
      if (logContainer.value) {
        logContainer.value.scrollTop = logContainer.value.scrollHeight;
      }
    });
  },
);
</script>

<style scoped>
.progress-section {
  margin-top: 20px;
}
.progress-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
}
.progress-header h3 {
  margin: 0;
  font-size: 16px;
  letter-spacing: 1px;
}

.progress-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}
.btn-control {
  min-width: 86px;
  padding: 8px 14px;
  background: var(--bg-dark);
  border: 1px solid var(--border-gold);
  border-radius: 4px;
  color: var(--paper-white);
  cursor: pointer;
  transition: all 0.3s;
  font-family: var(--font-primary);
}
.btn-control:hover:not(:disabled) {
  border-color: var(--gold-accent);
  color: var(--gold-light);
  background: rgba(212, 168, 67, 0.08);
}
.btn-continue:hover:not(:disabled) {
  background: rgba(76, 175, 80, 0.12);
  border-color: #4caf50;
  color: #8fe28f;
}
.btn-cancel:hover:not(:disabled) {
  background: var(--cinnabar);
  color: white;
  border-color: var(--cinnabar);
}
.btn-control:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.progress-bar-container {
  position: relative;
  height: 32px;
  background: var(--bg-dark);
  border: 1px solid var(--border-gold);
  border-radius: 4px;
  overflow: hidden;
  margin-bottom: 16px;
}
.progress-bar {
  height: 100%;
  background: linear-gradient(
    90deg,
    var(--cinnabar-dark),
    var(--cinnabar),
    var(--cinnabar-light)
  );
  transition: width 0.3s ease;
}
.progress-text {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  color: white;
  font-weight: bold;
  font-size: 14px;
  text-shadow: 1px 1px 3px rgba(0, 0, 0, 0.8);
}

.progress-details {
  margin-bottom: 20px;
}
.progress-details p {
  margin: 8px 0;
  color: var(--paper-white);
  font-size: 14px;
}
.error-text {
  color: #ff4444;
}

.progress-log {
  background: var(--bg-dark);
  border: 1px solid var(--border-gold);
  border-radius: 6px;
  padding: 16px;
  max-height: 300px;
  overflow-y: auto;
}
.progress-log h4 {
  color: var(--gold-accent);
  margin: 0 0 12px 0;
  font-size: 14px;
  letter-spacing: 1px;
}
.log-content {
  font-family: "Courier New", monospace;
  font-size: 13px;
  line-height: 1.6;
}
.log-content p {
  margin: 4px 0;
  padding: 2px 0;
}
.log-content .info {
  color: var(--ink-light);
}
.log-content .success {
  color: #4caf50;
}
.log-content .error {
  color: #ff4444;
}
.log-content .warning {
  color: #ffc107;
}

.cinnabar-text {
  color: var(--cinnabar);
  letter-spacing: 1px;
}

@media (max-width: 700px) {
  .progress-header,
  .progress-actions {
    width: 100%;
  }
  .btn-control {
    flex: 1;
    min-width: 0;
  }
}
</style>
