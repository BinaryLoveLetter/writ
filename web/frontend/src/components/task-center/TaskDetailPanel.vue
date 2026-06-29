<template>
  <div class="task-detail-panel" data-testid="task-detail-panel">
    <template v-if="taskType === 'low_score_revision_batch'">
      <div class="detail-summary">
        <span>批次条目 {{ detailItems.length }}</span>
        <span v-if="detailSummary.failed_count"
          >失败 {{ detailSummary.failed_count }}</span
        >
        <span v-if="detailSummary.pending_count"
          >待处理 {{ detailSummary.pending_count }}</span
        >
      </div>
      <div class="detail-items">
        <div
          v-for="item in detailItems"
          :key="`${taskId}-${item.chapter_number}-${item.execution_status}`"
          class="detail-item"
          :class="item.execution_status"
        >
          <span>#{{ item.chapter_number }}</span>
          <span>{{ item.title || "未命名章节" }}</span>
          <span>{{ itemStatusText(item.execution_status) }}</span>
          <small v-if="item.error">{{ item.error }}</small>
          <button
            v-if="item.chapter_number"
            class="chapter-pill"
            :aria-label="`打开第${item.chapter_number}章`"
            @click="$emit('open-chapter-number', item.chapter_number)"
          >
            打开
          </button>
        </div>
      </div>
    </template>

    <template v-else>
      <div class="detail-summary">
        <span>事件 {{ generationEvents.length }}</span>
        <span v-if="detailSummary.error_count"
          >错误 {{ detailSummary.error_count }}</span
        >
        <span v-if="detailSummary.warning_count"
          >警告 {{ detailSummary.warning_count }}</span
        >
      </div>
      <div class="detail-items">
        <div
          v-for="event in generationEvents"
          :key="event.id || `${event.event_type}-${event.created_at}`"
          class="detail-item"
          :class="event.severity"
        >
          <span>{{ eventTypeText(event.event_type) }}</span>
          <span v-if="event.chapter_number">#{{ event.chapter_number }}</span>
          <small>{{ event.message }}</small>
        </div>
      </div>
    </template>
  </div>
</template>

<script setup>
import { eventTypeText, itemStatusText } from "../../utils/taskCenter";

defineProps({
  taskId: {
    type: String,
    required: true,
  },
  taskType: {
    type: String,
    required: true,
  },
  detailSummary: {
    type: Object,
    default: () => ({}),
  },
  detailItems: {
    type: Array,
    default: () => [],
  },
  generationEvents: {
    type: Array,
    default: () => [],
  },
});

defineEmits(["open-chapter-number"]);
</script>

<style scoped>
.task-detail-panel {
  margin-top: 10px;
  padding: 10px;
  border: 1px solid rgba(212, 168, 67, 0.22);
  border-radius: 6px;
  background: rgba(212, 168, 67, 0.06);
}

.detail-summary,
.detail-items {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.detail-summary {
  margin-bottom: 8px;
  color: var(--gold-light);
  font-size: 12px;
}

.detail-items {
  display: grid;
}

.detail-item {
  display: grid;
  grid-template-columns: auto minmax(120px, 1fr) auto minmax(0, 1.4fr) auto;
  gap: 8px;
  align-items: center;
  padding: 6px 8px;
  color: var(--ink-light);
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.14);
  font-size: 12px;
}

.detail-item.failed,
.detail-item.error {
  border-color: rgba(244, 67, 54, 0.3);
  color: #ff9b9b;
}

.detail-item.completed {
  border-color: rgba(76, 175, 80, 0.28);
  color: #8fe28f;
}

.detail-item.warning {
  border-color: rgba(255, 193, 7, 0.3);
  color: #ffc107;
}

.detail-item small {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.chapter-pill {
  padding: 3px 8px;
  border: 1px solid rgba(244, 67, 54, 0.45);
  border-radius: 12px;
  color: #ff9b9b;
  background: rgba(244, 67, 54, 0.12);
  cursor: pointer;
  font-size: 12px;
}

.chapter-pill:hover {
  background: rgba(244, 67, 54, 0.22);
}

@media (max-width: 760px) {
  .detail-item {
    grid-template-columns: 1fr;
  }
}
</style>
