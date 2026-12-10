<template>
  <div
    class="timeline-node"
    :data-testid="`generation-timeline-phase-${phase.phase}`"
    :class="phaseClass"
  >
    <div class="node-indicator">
      <span class="node-icon">{{ phaseIcon }}</span>
      <div v-if="!isLast" class="node-connector" :class="connectorClass"></div>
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
        v-if="phase.phase === 'quality_check' && phase.overall_score != null"
        class="node-extra"
      >
        <span class="quality-badge" :class="scoreClass(phase.overall_score)">
          评分 {{ phase.overall_score.toFixed(0) }}
        </span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from "vue";

const props = defineProps({
  phase: { type: Object, required: true },
  isLast: { type: Boolean, default: false },
});

const phaseClass = computed(() => "phase-" + props.phase.status);

const phaseIcon = computed(() => {
  if (props.phase.status === "completed") return "✅";
  if (props.phase.status === "failed") return "❌";
  if (props.phase.status === "active") return "🔄";
  return "⏸️";
});

const connectorClass = computed(() => {
  if (props.phase.status === "completed") return "connector-done";
  if (props.phase.status === "active" || props.phase.status === "failed")
    return "connector-active";
  return "connector-pending";
});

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
</script>

<style scoped>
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
</style>
