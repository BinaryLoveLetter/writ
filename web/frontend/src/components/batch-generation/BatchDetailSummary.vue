<template>
  <div class="batch-detail-summary">
    <div class="batch-detail-header">
      <div>
        <h4>{{ batch.name || "未命名批次" }}</h4>
        <span class="batch-status-tag" :class="batch.status">
          {{ statusLabels[batch.status] || batch.status }}
        </span>
      </div>
      <span class="batch-time">{{ formatTime(batch.created_at) }}</span>
    </div>

    <div class="batch-overview">
      <div class="overview-item">
        <strong data-testid="batch-total">{{ overview?.total || 0 }}</strong>
        <span>总数</span>
      </div>
      <div class="overview-item">
        <strong data-testid="batch-running">{{
          overview?.running || 0
        }}</strong>
        <span>运行中</span>
      </div>
      <div class="overview-item">
        <strong data-testid="batch-completed">{{
          overview?.completed || 0
        }}</strong>
        <span>已完成</span>
      </div>
      <div class="overview-item">
        <strong data-testid="batch-failed">{{ overview?.failed || 0 }}</strong>
        <span>失败</span>
      </div>
      <div class="overview-item">
        <strong data-testid="batch-estimated-calls">{{
          estimatedCallCount
        }}</strong>
        <span>预计调用</span>
      </div>
    </div>

    <div class="batch-controls">
      <button
        v-if="canStart"
        class="btn-gothic btn-primary btn-small"
        data-testid="batch-btn-start"
        @click="$emit('start')"
      >
        启动
      </button>
      <button
        v-if="canPause"
        class="btn-gothic btn-small"
        data-testid="batch-btn-pause"
        @click="$emit('pause')"
      >
        暂停
      </button>
      <button
        v-if="batchStatus === 'paused'"
        class="btn-gothic btn-primary btn-small"
        data-testid="batch-btn-resume"
        @click="$emit('resume')"
      >
        继续
      </button>
      <button
        v-if="canCancel"
        class="btn-gothic btn-small btn-danger"
        data-testid="batch-btn-cancel"
        @click="$emit('cancel')"
      >
        取消
      </button>
      <button
        v-if="canRetry && batchStatus !== 'running'"
        class="btn-gothic btn-small"
        data-testid="batch-btn-retry"
        @click="$emit('retry')"
      >
        重试失败
      </button>
    </div>
  </div>
</template>

<script setup>
import { formatTime } from "../../utils/batchGenerationView";

defineProps({
  batch: { type: Object, required: true },
  overview: { type: Object, default: null },
  estimatedCallCount: { type: Number, default: 0 },
  batchStatus: { type: String, required: true },
  statusLabels: { type: Object, required: true },
  canStart: { type: Boolean, default: false },
  canPause: { type: Boolean, default: false },
  canCancel: { type: Boolean, default: false },
  canRetry: { type: Boolean, default: false },
});

defineEmits(["start", "pause", "resume", "cancel", "retry"]);
</script>

<style scoped>
.batch-detail-summary {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.batch-detail-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.batch-detail-header h4 {
  margin: 0 0.5rem 0 0;
  display: inline;
}

.batch-time {
  font-size: 0.75rem;
  color: var(--color-muted, #888);
}

.batch-status-tag {
  display: inline-block;
  padding: 0.15rem 0.5rem;
  border-radius: 3px;
  font-size: 0.75rem;
  font-weight: 600;
}

.batch-status-tag.pending {
  background: #3a3a3a;
  color: #aaa;
}

.batch-status-tag.running {
  background: #1a3a5c;
  color: #5ba0d0;
}

.batch-status-tag.paused {
  background: #3a3a1a;
  color: #d0c050;
}

.batch-status-tag.completed {
  background: #1a3a1a;
  color: #50c050;
}

.batch-status-tag.completed_with_issues {
  background: #3a2a1a;
  color: #d09050;
}

.batch-status-tag.failed {
  background: #3a1a1a;
  color: #d05050;
}

.batch-status-tag.cancelled {
  background: #2a2a2a;
  color: #888;
}

.batch-status-tag.cancelling {
  background: #2a2a2a;
  color: #d09050;
}

.batch-overview {
  display: flex;
  gap: 1rem;
  flex-wrap: wrap;
  padding: 0.75rem;
  background: rgba(255, 255, 255, 0.03);
  border-radius: 6px;
}

.overview-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  min-width: 60px;
}

.overview-item strong {
  font-size: 1.2rem;
}

.overview-item span {
  font-size: 0.75rem;
  color: var(--color-muted, #888);
}

.batch-controls {
  display: flex;
  gap: 0.5rem;
  flex-wrap: wrap;
}
</style>
