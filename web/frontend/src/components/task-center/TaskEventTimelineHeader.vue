<template>
  <div class="timeline-header">
    <h4>任务事件时间线</h4>
    <div class="timeline-stats">
      <span
        >事件 {{ timelineSummary.event_count }} /
        {{ timelineSummary.total_event_count }}</span
      >
      <span v-if="timelineSummary.warning_count"
        >警告 {{ timelineSummary.warning_count }}</span
      >
      <span v-if="timelineSummary.error_count"
        >错误 {{ timelineSummary.error_count }}</span
      >
    </div>
  </div>
</template>

<script setup>
defineProps({
  timelineSummary: {
    type: Object,
    required: true,
  },
});
</script>

<style scoped>
.timeline-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
}
.timeline-header h4 {
  margin: 0;
  color: #90caf9;
  font-size: 14px;
}
.timeline-stats {
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 8px;
  color: var(--ink-light);
  font-size: 12px;
}
@media (max-width: 760px) {
  .timeline-header {
    grid-template-columns: 1fr;
    align-items: flex-start;
  }
  .timeline-stats {
    justify-content: flex-start;
  }
}
</style>
