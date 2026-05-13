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

    <div
      v-if="nextActions.length > 0"
      class="next-actions"
      data-testid="pipeline-next-actions"
    >
      <div class="next-actions-head">
        <h4>后续动作</h4>
        <span>生成终态后的自动化入口</span>
      </div>
      <div class="next-action-list">
        <button
          v-for="action in nextActions"
          :key="action.action"
          class="next-action-button"
          type="button"
          :data-testid="`pipeline-action-${action.action}`"
          :disabled="actionRunning === action.action"
          @click="$emit('run-action', action)"
        >
          <span class="next-action-title">{{
            actionTitle(action.action)
          }}</span>
          <span class="next-action-desc">{{ action.description }}</span>
          <span class="next-action-method">{{
            actionRunning === action.action ? "执行中" : action.method || "GET"
          }}</span>
        </button>
      </div>
    </div>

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

function actionTitle(action) {
  const labels = {
    publish_readiness: "运行发布检查",
    export: "导出成稿",
    review_failed_chapters: "复查失败章节",
    resume_or_regenerate: "检查断点",
    inspect_checkpoint: "检查断点",
  };
  return labels[action] || action || "执行动作";
}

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

.next-actions {
  margin-bottom: 18px;
  padding: 14px;
  border: 1px solid var(--border-gold);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.18);
}
.next-actions-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  margin-bottom: 10px;
}
.next-actions-head h4 {
  margin: 0;
  color: var(--gold-accent);
  font-size: 14px;
  letter-spacing: 1px;
}
.next-actions-head span {
  color: var(--ink-light);
  font-size: 12px;
}
.next-action-list {
  display: grid;
  gap: 8px;
}
.next-action-button {
  display: grid;
  grid-template-columns: minmax(120px, auto) minmax(0, 1fr) auto;
  align-items: center;
  gap: 10px;
  width: 100%;
  padding: 10px 12px;
  border: 1px solid var(--border-ink);
  border-radius: 4px;
  background: rgba(15, 15, 18, 0.72);
  color: var(--paper-white);
  text-align: left;
  cursor: pointer;
  transition: all 0.2s;
  font-family: var(--font-primary);
}
.next-action-button:hover:not(:disabled) {
  border-color: var(--gold-accent);
  background: rgba(212, 168, 67, 0.08);
}
.next-action-button:disabled {
  opacity: 0.58;
  cursor: wait;
}
.next-action-title {
  color: var(--paper-white);
  font-weight: 600;
  white-space: nowrap;
}
.next-action-desc {
  color: var(--ink-light);
  font-size: 12px;
  line-height: 1.45;
}
.next-action-method {
  justify-self: end;
  padding: 2px 8px;
  border: 1px solid var(--border-gold);
  border-radius: 10px;
  color: var(--gold-light);
  font-size: 11px;
  white-space: nowrap;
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
  .next-actions-head {
    align-items: flex-start;
    flex-direction: column;
  }
  .progress-actions {
    width: 100%;
  }
  .btn-control {
    flex: 1;
    min-width: 0;
  }
  .next-action-button {
    grid-template-columns: 1fr;
  }
  .next-action-method {
    justify-self: start;
  }
}
</style>
