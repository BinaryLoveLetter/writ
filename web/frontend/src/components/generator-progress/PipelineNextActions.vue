<template>
  <div
    v-if="actions.length > 0"
    class="next-actions"
    data-testid="pipeline-next-actions"
  >
    <div class="next-actions-head">
      <h4>后续动作</h4>
      <span>生成终态后的自动化入口</span>
    </div>
    <div class="next-action-list">
      <button
        v-for="action in actions"
        :key="action.action"
        class="next-action-button"
        type="button"
        :data-testid="`pipeline-action-${action.action}`"
        :disabled="actionRunning === action.action"
        @click="$emit('run-action', action)"
      >
        <span class="next-action-title">{{ actionTitle(action.action) }}</span>
        <span class="next-action-desc">{{ action.description }}</span>
        <span class="next-action-method">{{
          actionRunning === action.action ? "执行中" : action.method || "GET"
        }}</span>
      </button>
    </div>
  </div>
</template>

<script setup>
defineProps({
  actions: { type: Array, default: () => [] },
  actionRunning: { type: String, default: "" },
});

defineEmits(["run-action"]);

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
</script>

<style scoped>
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

@media (max-width: 700px) {
  .next-actions-head {
    align-items: flex-start;
    flex-direction: column;
  }
  .next-action-button {
    grid-template-columns: 1fr;
  }
  .next-action-method {
    justify-self: start;
  }
}
</style>
