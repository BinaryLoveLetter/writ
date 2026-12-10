<template>
  <div class="timeline-footer">
    <button
      class="btn-gothic btn-small"
      type="button"
      :disabled="eventLoading"
      data-testid="load-more-events"
      @click="$emit('load-more')"
    >
      {{ eventLoading ? "加载中..." : "查看更多事件" }}
    </button>
    <span>已显示 {{ taskEventCount }} / {{ totalCount }}</span>
  </div>
</template>

<script setup>
defineProps({
  eventLoading: {
    type: Boolean,
    default: false,
  },
  taskEventCount: {
    type: Number,
    default: 0,
  },
  totalCount: {
    type: Number,
    default: 0,
  },
});

defineEmits(["load-more"]);
</script>

<style scoped>
.timeline-footer {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  color: var(--ink-light);
  font-size: 12px;
}
</style>
