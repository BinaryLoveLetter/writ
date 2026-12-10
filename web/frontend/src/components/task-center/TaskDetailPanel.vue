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

    <template v-else-if="taskType === 'batch_generation'">
      <div class="detail-summary">
        <span>批次作品 {{ detailItems.length }}</span>
        <span v-if="batchFailedCount">失败 {{ batchFailedCount }}</span>
        <span v-if="batchCancelledCount">已取消 {{ batchCancelledCount }}</span>
        <span>事件 {{ generationEvents.length }}</span>
      </div>

      <div v-if="batchFuseSummary" class="detail-fuse-summary">
        <span>熔断</span>
        <strong>{{ batchFuseSummary.reason }}</strong>
        <small>{{ fuseMetaText(batchFuseSummary) }}</small>
        <a
          v-if="batchFuseSummary.repair_plan_target"
          class="repair-link"
          :href="batchFuseSummary.repair_plan_target"
          target="_blank"
          rel="noreferrer"
        >
          修复计划
        </a>
      </div>

      <div class="detail-items batch-item-grid">
        <div
          v-for="item in detailItems"
          :key="
            item.item_id || `${taskId}-${item.novel_id}-${item.order_index}`
          "
          class="detail-item batch-detail-item"
          :class="item.status"
        >
          <span>#{{ Number(item.order_index || 0) + 1 }}</span>
          <span>{{ item.novel_id || "未知作品" }}</span>
          <span>{{ statusText(item.status) }}</span>
          <small>
            完成 {{ item.completed_chapter_count || 0 }}/{{
              item.total_chapters || "-"
            }}
            章
          </small>
          <small v-if="item.failed_chapter_count">
            失败 {{ item.failed_chapter_count }}
          </small>
          <small v-if="item.runtime_integrity_check_interval">
            熔断间隔 {{ item.runtime_integrity_check_interval }} 章
          </small>
          <small v-if="item.export_status">{{ item.export_status }}</small>
          <small v-if="item.error_summary" class="detail-error-message">
            {{ item.error_summary }}
          </small>
        </div>
      </div>

      <div v-if="generationEvents.length > 0" class="detail-subtitle">
        批次事件
      </div>
      <div v-if="generationEvents.length > 0" class="detail-items">
        <div
          v-for="event in generationEvents"
          :key="event.id || `${event.event_type}-${event.created_at}`"
          class="detail-item batch-event-item"
          :class="event.severity"
        >
          <span>{{ eventTypeText(event.event_type) }}</span>
          <span v-if="event.chapter_number">#{{ event.chapter_number }}</span>
          <small>{{ event.message }}</small>
          <small v-if="event.fuse_summary" class="detail-error-message">
            {{ fuseMetaText(event.fuse_summary) }}
          </small>
          <a
            v-if="eventRepairTarget(event)"
            class="repair-link"
            :href="eventRepairTarget(event)"
            target="_blank"
            rel="noreferrer"
          >
            修复计划
          </a>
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
import { computed } from "vue";
import {
  eventTypeText,
  itemStatusText,
  statusText,
} from "../../utils/taskCenter";

const props = defineProps({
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

const batchFailedCount = computed(
  () => props.detailItems.filter((item) => item.status === "failed").length,
);

const batchCancelledCount = computed(
  () => props.detailItems.filter((item) => item.status === "cancelled").length,
);

const batchFuseSummary = computed(() => {
  const event = props.generationEvents.find((item) => item.fuse_summary);
  return event?.fuse_summary || null;
});

function fuseMetaText(summary) {
  if (!summary) return "";
  const parts = [];
  if (summary.trigger_chapter_number) {
    parts.push(`触发章节 #${summary.trigger_chapter_number}`);
  } else if (summary.completed_chapter_count) {
    parts.push(`已完成 ${summary.completed_chapter_count} 章时触发`);
  }
  if (summary.blocker_count) {
    parts.push(`结构 blocker ${summary.blocker_count} 个`);
  }
  if (summary.cancelled_pending_items) {
    parts.push(`已取消剩余 ${summary.cancelled_pending_items} 个条目`);
  }
  return parts.join("；");
}

function eventRepairTarget(event) {
  return (
    event?.repair_summary?.repair_plan_target ||
    event?.fuse_summary?.repair_plan_target ||
    ""
  );
}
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

.detail-subtitle {
  margin: 10px 0 6px;
  color: var(--ink-muted);
  font-size: 12px;
}

.detail-fuse-summary {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr);
  gap: 6px 8px;
  align-items: center;
  margin-bottom: 8px;
  padding: 7px 9px;
  border: 1px solid rgba(244, 67, 54, 0.35);
  border-radius: 6px;
  background: rgba(244, 67, 54, 0.08);
  color: var(--ink-light);
  font-size: 12px;
}

.detail-fuse-summary span {
  color: #ff9b9b;
  white-space: nowrap;
}

.detail-fuse-summary strong,
.detail-fuse-summary small {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.detail-fuse-summary small {
  grid-column: 2;
  color: var(--ink-muted);
}

.detail-fuse-summary .repair-link {
  grid-column: 2;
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

.detail-item.cancelled {
  border-color: rgba(255, 255, 255, 0.12);
  color: rgba(224, 224, 224, 0.72);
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

.batch-item-grid {
  grid-template-columns: 1fr;
}

.batch-detail-item {
  grid-template-columns:
    auto minmax(120px, 1fr) auto auto auto auto
    minmax(0, 1.2fr);
}

.batch-event-item {
  grid-template-columns: auto auto minmax(0, 1fr) minmax(0, 1fr);
}

.detail-error-message {
  color: #ff9b9b;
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

.repair-link {
  color: #90caf9;
  text-decoration: none;
  white-space: nowrap;
}

.repair-link:hover {
  text-decoration: underline;
}

@media (max-width: 760px) {
  .detail-item {
    grid-template-columns: 1fr;
  }
}
</style>
