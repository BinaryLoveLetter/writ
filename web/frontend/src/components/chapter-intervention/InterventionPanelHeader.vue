<template>
  <div class="intervention-header">
    <div>
      <h3 class="cinnabar-text">章节人工干预</h3>
      <p>离线汇总短章、发布问题、自检状态和可执行动作</p>
    </div>
    <button
      class="btn-gothic btn-small"
      data-testid="intervention-refresh"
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
.intervention-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  margin-bottom: 16px;
}

.intervention-header h3 {
  margin: 0 0 4px 0;
  font-size: 18px;
}

.intervention-header p {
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
  .intervention-header {
    grid-template-columns: 1fr;
    align-items: flex-start;
  }
}
</style>
