<template>
  <div class="workspace-header">
    <div>
      <h3 class="cinnabar-text">Web 创作工作台</h3>
      <p>作品、生成任务、发布检查和下一步动作</p>
    </div>
    <button
      class="btn-gothic btn-small"
      data-testid="workspace-refresh"
      :disabled="loading"
      @click="$emit('refresh')"
    >
      {{ loading ? "刷新中..." : "刷新" }}
    </button>
  </div>
</template>

<script setup>
defineProps({
  loading: { type: Boolean, default: false },
});

defineEmits(["refresh"]);
</script>

<style scoped>
.workspace-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  margin-bottom: 16px;
}

.workspace-header h3 {
  margin: 0 0 4px 0;
  font-size: 18px;
}

.workspace-header p {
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

@media (max-width: 900px) {
  .workspace-header {
    align-items: flex-start;
  }
}
</style>
