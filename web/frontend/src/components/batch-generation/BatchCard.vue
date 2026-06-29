<template>
  <div class="batch-card">
    <div class="batch-card-header">
      <div>
        <strong data-testid="batch-name">{{
          batch.name || "未命名批次"
        }}</strong>
        <span class="batch-status-tag" :class="batch.status">
          {{ statusLabels[batch.status] || batch.status }}
        </span>
      </div>
      <span class="batch-time">{{ formatTime(batch.created_at) }}</span>
    </div>
    <div class="batch-card-progress">
      <div class="batch-progress-bar">
        <div
          class="batch-progress-fill"
          :style="{ width: batchProgressPercent(batch) + '%' }"
          :class="batchProgressClass(batch)"
        ></div>
      </div>
      <span class="batch-progress-text">
        {{ batch.completed_items }}/{{ batch.total_items }} 完成
        <template v-if="batch.failed_items"
          >，{{ batch.failed_items }} 失败</template
        >
      </span>
    </div>
    <div class="batch-card-actions">
      <button
        class="btn-gothic btn-small"
        data-testid="batch-view-detail"
        @click="$emit('load-batch', batch.batch_id)"
      >
        查看详情
      </button>
      <button
        v-if="isTerminalBatch(batch.status)"
        class="btn-gothic btn-small btn-danger"
        data-testid="batch-delete"
        @click="$emit('delete-batch', batch.batch_id)"
      >
        删除
      </button>
    </div>
  </div>
</template>

<script setup>
import {
  batchProgressClass,
  batchProgressPercent,
  formatTime,
  isTerminalBatch,
} from "../../utils/batchGenerationView";

defineProps({
  batch: { type: Object, required: true },
  statusLabels: { type: Object, required: true },
});

defineEmits(["load-batch", "delete-batch"]);
</script>

<style scoped>
.batch-card {
  border: 1px solid var(--color-border, #444);
  border-radius: 6px;
  padding: 0.75rem;
}

.batch-card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 0.5rem;
}

.batch-card-header strong {
  margin-right: 0.5rem;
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

.batch-card-progress {
  margin-bottom: 0.5rem;
}

.batch-progress-bar {
  height: 6px;
  background: #333;
  border-radius: 3px;
  overflow: hidden;
  margin-bottom: 0.25rem;
}

.batch-progress-fill {
  height: 100%;
  background: #5ba0d0;
  transition: width 0.3s;
}

.batch-progress-fill.success {
  background: #50c050;
}
.batch-progress-fill.warning {
  background: #d09050;
}
.batch-progress-fill.error {
  background: #d05050;
}

.batch-progress-text {
  font-size: 0.8rem;
  color: var(--color-muted, #888);
}

.batch-card-actions {
  display: flex;
  gap: 0.5rem;
  flex-wrap: wrap;
}
</style>
