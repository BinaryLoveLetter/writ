<template>
  <section
    class="generation-timeline"
    data-testid="generation-timeline"
    aria-label="生成流程时间线"
  >
    <div class="timeline-header">
      <h4>📋 生成流程</h4>
      <span v-if="taskId" class="timeline-task-id">任务: {{ taskId }}</span>
    </div>

    <div v-if="loading && !phases.length" class="timeline-empty">加载中...</div>
    <div v-else-if="!phases.length" class="timeline-empty">暂无生成数据</div>

    <div v-else class="timeline-track" data-testid="generation-timeline-track">
      <div
        v-for="(phase, idx) in phases"
        :key="phase.phase"
        class="timeline-node"
        :data-testid="`generation-timeline-phase-${phase.phase}`"
        :class="phaseClass(phase)"
      >
        <div class="node-indicator">
          <span class="node-icon">{{ phaseIcon(phase) }}</span>
          <div
            v-if="idx < phases.length - 1"
            class="node-connector"
            :class="connectorClass(phase)"
          ></div>
        </div>

        <div class="node-body">
          <div class="node-label">{{ phase.label }}</div>
          <div v-if="phase.status === 'completed'" class="node-meta">
            <span class="node-status status-done">已完成</span>
            <span v-if="phase.duration_ms" class="node-duration">{{
              formatDuration(phase.duration_ms)
            }}</span>
          </div>
          <div v-else-if="phase.status === 'failed'" class="node-meta">
            <span class="node-status status-failed">失败</span>
          </div>
          <div v-else-if="phase.status === 'active'" class="node-meta">
            <span class="node-status status-active">进行中</span>
          </div>
          <div v-else class="node-meta">
            <span class="node-status status-pending">等待中</span>
          </div>

          <div
            v-if="
              phase.phase === 'quality_check' && phase.overall_score != null
            "
            class="node-extra"
          >
            <span
              class="quality-badge"
              :class="scoreClass(phase.overall_score)"
            >
              评分 {{ phase.overall_score.toFixed(0) }}
            </span>
          </div>
        </div>
      </div>
    </div>

    <div v-if="errorSummary" class="timeline-error">
      <span class="error-label">失败原因：</span>
      <span class="error-text">{{ errorSummary }}</span>
    </div>

    <div v-if="retryCount > 0" class="timeline-retry">
      已重试 {{ retryCount }} 次
    </div>
  </section>
</template>

<script setup>
import { ref, watch, onUnmounted } from "vue";
import axios from "../utils/axios";

const props = defineProps({
  taskId: { type: String, default: "" },
  autoPoll: { type: Boolean, default: true },
});

const loading = ref(false);
const phases = ref([]);
const errorSummary = ref("");
const retryCount = ref(0);
let _pollTimer = null;

function phaseClass(phase) {
  return "phase-" + phase.status;
}

function phaseIcon(phase) {
  if (phase.status === "completed") return "✅";
  if (phase.status === "failed") return "❌";
  if (phase.status === "active") return "🔄";
  return "⏸️";
}

function connectorClass(phase) {
  if (phase.status === "completed") return "connector-done";
  if (phase.status === "active" || phase.status === "failed")
    return "connector-active";
  return "connector-pending";
}

function scoreClass(score) {
  if (score >= 80) return "score-good";
  if (score >= 60) return "score-warn";
  return "score-bad";
}

function formatDuration(ms) {
  if (!ms) return "";
  if (ms < 1000) return ms + "ms";
  return (ms / 1000).toFixed(1) + "s";
}

async function fetchOverview() {
  if (!props.taskId) return;
  loading.value = true;
  try {
    const { data } = await axios.get(
      `/generator/tasks/${props.taskId}/phase-overview`,
    );
    if (data.success && data.data) {
      phases.value = data.data.phases || [];
      errorSummary.value = data.data.error_summary || "";
      retryCount.value = data.data.retry_count || 0;
    }
  } catch {
    // 静默失败
  } finally {
    loading.value = false;
  }
}

function startPolling() {
  stopPolling();
  if (!props.autoPoll) return;
  fetchOverview();
  _pollTimer = setInterval(fetchOverview, 3000);
}

function stopPolling() {
  if (_pollTimer) {
    clearInterval(_pollTimer);
    _pollTimer = null;
  }
}

watch(
  () => props.taskId,
  (newId) => {
    if (newId) {
      startPolling();
    } else {
      stopPolling();
    }
  },
  { immediate: true },
);

onUnmounted(() => stopPolling());
</script>

<style scoped>
.generation-timeline {
  padding: 12px;
  margin-bottom: 16px;
  border: 1px solid var(--border-gold);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.16);
}

.timeline-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.timeline-header h4 {
  margin: 0;
  color: var(--gold-accent);
  font-size: 14px;
  letter-spacing: 1px;
}

.timeline-task-id {
  color: var(--ink-light);
  font-size: 11px;
  font-family: monospace;
}

.timeline-empty {
  padding: 16px;
  text-align: center;
  color: var(--ink-light);
  font-size: 13px;
}

.timeline-track {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.timeline-node {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  min-height: 36px;
}

.node-indicator {
  display: flex;
  flex-direction: column;
  align-items: center;
  width: 28px;
  flex-shrink: 0;
  padding-top: 2px;
}

.node-icon {
  font-size: 14px;
  line-height: 1;
}

.node-connector {
  width: 2px;
  flex: 1;
  min-height: 16px;
  margin: 2px 0;
  border-radius: 1px;
}

.connector-done {
  background: var(--jade-light);
}
.connector-active {
  background: var(--gold-accent);
}
.connector-pending {
  background: var(--border-ink);
}

.node-body {
  flex: 1;
  padding-bottom: 8px;
  min-height: 32px;
}

.node-label {
  font-size: 13px;
  color: var(--paper-white);
}

.phase-pending .node-label {
  color: var(--ink-light);
}
.phase-pending .node-icon {
  opacity: 0.4;
}

.node-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 2px;
}

.node-status {
  font-size: 11px;
}

.status-done {
  color: var(--jade-light);
}
.status-failed {
  color: var(--cinnabar-light);
}
.status-active {
  color: var(--gold-accent);
  font-weight: 600;
}
.status-pending {
  color: var(--ink-medium);
}

.node-duration {
  font-size: 11px;
  color: var(--ink-light);
  font-family: monospace;
}

.node-extra {
  margin-top: 3px;
}

.quality-badge {
  display: inline-block;
  padding: 1px 8px;
  font-size: 11px;
  border-radius: 10px;
}

.score-good {
  background: rgba(71, 161, 111, 0.15);
  color: var(--jade-light);
}
.score-warn {
  background: rgba(212, 168, 67, 0.15);
  color: var(--gold-accent);
}
.score-bad {
  background: rgba(201, 64, 50, 0.15);
  color: var(--cinnabar-light);
}

.timeline-error {
  margin-top: 10px;
  padding: 8px 12px;
  background: rgba(201, 64, 50, 0.08);
  border: 1px solid rgba(201, 64, 50, 0.25);
  border-radius: 4px;
  font-size: 12px;
}

.error-label {
  color: var(--cinnabar-light);
  font-weight: 600;
}

.error-text {
  color: var(--ink-light);
  word-break: break-word;
}

.timeline-retry {
  margin-top: 6px;
  font-size: 12px;
  color: var(--gold-accent);
}
</style>
