<template>
  <div class="task-summary-block">
    <TaskSummaryHeader :task="task" />

    <div
      v-if="task.next_action_summary"
      class="task-next-action"
      :class="task.next_action_summary.severity"
      data-testid="task-next-action"
    >
      <span>下一步</span>
      <strong>{{ task.next_action_summary.label }}</strong>
      <small>{{ task.next_action_summary.message }}</small>
    </div>

    <div
      v-if="task.fuse_summary"
      class="task-fuse-summary"
      data-testid="task-fuse-summary"
    >
      <span>熔断原因</span>
      <strong>{{ task.fuse_summary.reason }}</strong>
      <small>{{ fuseMetaText(task.fuse_summary) }}</small>
      <a
        v-if="task.fuse_summary.repair_plan_target"
        class="repair-link"
        :href="task.fuse_summary.repair_plan_target"
        target="_blank"
        rel="noreferrer"
      >
        修复计划
      </a>
    </div>

    <div
      v-if="task.event_count"
      class="task-diagnostics"
      data-testid="task-diagnostics"
    >
      <div class="diagnostics-summary">
        <span>事件 {{ task.event_count }}</span>
        <span v-if="task.warning_count">警告 {{ task.warning_count }}</span>
        <span v-if="task.error_count">错误 {{ task.error_count }}</span>
      </div>
      <div v-if="recentEvents(task).length > 0" class="diagnostics-events">
        <div
          v-for="event in recentEvents(task)"
          :key="event.id || `${event.event_type}-${event.created_at}`"
          class="diagnostic-event"
          :class="event.severity"
        >
          <span>{{ eventTypeText(event.event_type) }}</span>
          <span v-if="event.chapter_number">#{{ event.chapter_number }}</span>
          <small>{{ event.message }}</small>
        </div>
      </div>
    </div>

    <div v-if="failedNumbers(task).length > 0" class="failed-chapters">
      <span class="failed-label">失败章节</span>
      <button
        v-for="chapterNumber in failedNumbers(task)"
        :key="chapterNumber"
        class="chapter-pill"
        :aria-label="`打开第${chapterNumber}章`"
        @click="$emit('open-chapter-number', chapterNumber)"
      >
        #{{ chapterNumber }}
      </button>
    </div>
  </div>
</template>

<script setup>
import {
  eventTypeText,
  failedNumbers,
  recentEvents,
} from "../../utils/taskCenter";
import TaskSummaryHeader from "./TaskSummaryHeader.vue";

defineProps({
  task: {
    type: Object,
    required: true,
  },
});

defineEmits(["open-chapter-number"]);

function fuseMetaText(summary) {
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
</script>

<style scoped>
.task-next-action {
  display: grid;
  grid-template-columns: auto auto minmax(0, 1fr);
  gap: 8px;
  align-items: center;
  margin-top: 8px;
  padding: 7px 9px;
  border: 1px solid rgba(144, 202, 249, 0.22);
  border-radius: 6px;
  color: var(--ink-light);
  background: rgba(33, 150, 243, 0.06);
  font-size: 12px;
}

.task-next-action span {
  color: var(--ink-muted);
}

.task-next-action strong {
  color: #90caf9;
  font-weight: 700;
  white-space: nowrap;
}

.task-next-action small {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.task-next-action.error {
  border-color: rgba(244, 67, 54, 0.35);
  background: rgba(244, 67, 54, 0.08);
}

.task-next-action.error strong {
  color: #ff9b9b;
}

.task-next-action.warning {
  border-color: rgba(255, 193, 7, 0.35);
  background: rgba(255, 193, 7, 0.08);
}

.task-next-action.warning strong {
  color: #ffc107;
}

.task-next-action.success {
  border-color: rgba(76, 175, 80, 0.34);
  background: rgba(76, 175, 80, 0.08);
}

.task-next-action.success strong {
  color: #8fe28f;
}

.task-next-action.active {
  border-color: rgba(144, 202, 249, 0.34);
}

.task-fuse-summary {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr);
  gap: 6px 8px;
  align-items: center;
  margin-top: 8px;
  padding: 7px 9px;
  border: 1px solid rgba(244, 67, 54, 0.35);
  border-radius: 6px;
  background: rgba(244, 67, 54, 0.08);
  color: var(--ink-light);
  font-size: 12px;
}

.task-fuse-summary span {
  color: #ff9b9b;
  white-space: nowrap;
}

.task-fuse-summary strong,
.task-fuse-summary small {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.task-fuse-summary strong {
  color: var(--paper-white);
}

.task-fuse-summary small {
  grid-column: 2;
  color: var(--ink-muted);
}

.task-fuse-summary .repair-link {
  grid-column: 2;
  color: #90caf9;
  text-decoration: none;
  white-space: nowrap;
}

.task-fuse-summary .repair-link:hover {
  text-decoration: underline;
}

.task-diagnostics {
  margin-top: 8px;
  padding: 8px 9px;
  border: 1px solid rgba(144, 202, 249, 0.22);
  border-radius: 6px;
  background: rgba(33, 150, 243, 0.06);
}

.diagnostics-summary,
.diagnostics-events {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.diagnostics-summary {
  color: #90caf9;
  font-size: 12px;
  margin-bottom: 6px;
}

.diagnostic-event {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  max-width: 100%;
  padding: 3px 7px;
  color: var(--ink-light);
  border: 1px solid var(--border-ink);
  border-radius: 12px;
  font-size: 12px;
  background: rgba(0, 0, 0, 0.18);
}

.diagnostic-event.warning {
  color: #ffc107;
  border-color: rgba(255, 193, 7, 0.35);
}

.diagnostic-event.error {
  color: #ff7777;
  border-color: rgba(244, 67, 54, 0.35);
}

.diagnostic-event small {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.failed-chapters {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  margin-top: 10px;
}

.failed-label {
  color: #ff7777;
  font-size: 12px;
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
  .task-next-action {
    grid-template-columns: 1fr;
    align-items: flex-start;
  }
}
</style>
