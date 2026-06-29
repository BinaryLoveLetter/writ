<template>
  <div class="task-center-header">
    <div>
      <h3 class="cinnabar-text">生成任务中心</h3>
      <p>后台生成、批量修订、断点恢复和失败章节</p>
    </div>
    <button
      class="btn-gothic btn-small"
      :disabled="loading"
      aria-label="刷新任务"
      @click="$emit('refresh-tasks')"
    >
      {{ loading ? "刷新中..." : "刷新" }}
    </button>
  </div>
</template>

<script setup>
defineProps({
  loading: {
    type: Boolean,
    default: false,
  },
});

defineEmits(["refresh-tasks"]);
</script>

<style scoped>
.task-center-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  margin-bottom: 16px;
}

.task-center-header h3 {
  margin: 0 0 4px 0;
  font-size: 18px;
}

.task-center-header p {
  margin: 0;
  color: var(--ink-light);
  font-size: 13px;
}

.btn-small {
  padding: 7px 12px;
  font-size: 13px;
}

.cinnabar-text {
  color: var(--cinnabar);
  letter-spacing: 1px;
}

@media (max-width: 760px) {
  .task-center-header {
    align-items: flex-start;
  }
}
</style>
