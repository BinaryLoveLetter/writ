<template>
  <div class="queue-head">
    <strong>执行队列预览</strong>
    <span>
      {{ queuePreview.summary?.total_items || 0 }} 项 · 预计
      {{ queueEstimatedLlmCalls }} 次 LLM
    </span>
  </div>
  <div class="queue-safeguard">
    当前仅预览队列，不会直接调用 LLM 或返回正文。
  </div>
  <div
    v-if="queuePreview.stage_health_actions?.length"
    class="stage-health-actions"
  >
    <strong>阶段体检待办</strong>
    <div
      v-for="action in queuePreview.stage_health_actions"
      :key="action.type"
      class="stage-health-action"
      data-testid="self-check-stage-health-action"
    >
      <span>{{ action.label }}</span>
      <small>
        {{ action.story_scale_label || action.mode }} · 下一次体检：第{{
          action.next_check_chapter
        }}章
      </small>
      <ul v-if="action.checklist?.length">
        <li v-for="item in action.checklist" :key="item">{{ item }}</li>
      </ul>
    </div>
  </div>
  <div v-if="queuePreview.items?.length" class="queue-items">
    <button
      v-for="item in queuePreview.items"
      :key="`${item.status}-${item.chapter_number}`"
      type="button"
      class="queue-item"
      data-testid="self-check-queue-item"
      @click="$emit('open-queue-item', item)"
    >
      <strong>#{{ item.chapter_number }} {{ item.title }}</strong>
      <span>
        {{ selfCheckStatusText(item.status) }} ·
        {{ item.next_step_label }}
      </span>
    </button>
  </div>
  <button
    v-if="canExecuteQueue"
    type="button"
    class="btn-gothic btn-small btn-primary"
    data-testid="self-check-queue-execute"
    :disabled="executeLoading"
    @click="$emit('execute-queue')"
  >
    {{ executeLoading ? "执行中..." : "执行自检" }}
  </button>
</template>

<script setup>
import { selfCheckStatusText } from "../../utils/chapterInterventionView";

defineProps({
  queuePreview: { type: Object, required: true },
  queueEstimatedLlmCalls: { type: Number, default: 0 },
  canExecuteQueue: { type: Boolean, default: false },
  executeLoading: { type: Boolean, default: false },
});

defineEmits(["open-queue-item", "execute-queue"]);
</script>

<style scoped>
.queue-head {
  display: flex;
  justify-content: space-between;
  gap: 10px;
  color: var(--gold-light);
  font-size: 13px;
}

.queue-head span,
.queue-safeguard {
  color: var(--ink-light);
  font-size: 12px;
}

.queue-items {
  display: grid;
  gap: 6px;
}

.stage-health-actions {
  display: grid;
  gap: 6px;
  padding: 8px;
  border: 1px solid rgba(212, 168, 67, 0.24);
  border-radius: 6px;
  background: rgba(212, 168, 67, 0.06);
}

.stage-health-actions strong {
  color: var(--gold-light);
  font-size: 12px;
}

.stage-health-action {
  display: grid;
  gap: 3px;
  color: var(--paper-white);
  font-size: 12px;
}

.stage-health-action small {
  color: var(--ink-light);
}

.stage-health-action ul {
  margin: 2px 0 0 18px;
  padding: 0;
  color: var(--ink-light);
}

.queue-item {
  display: grid;
  gap: 3px;
  padding: 7px 9px;
  text-align: left;
  border: 1px solid var(--border-ink);
  border-radius: 6px;
  color: var(--paper-white);
  background: rgba(0, 0, 0, 0.16);
  cursor: pointer;
}

.queue-item span {
  color: var(--ink-light);
  font-size: 12px;
}
</style>
