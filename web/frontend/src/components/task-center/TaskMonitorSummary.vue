<template>
  <div
    class="task-monitor"
    :class="monitorHealth.level"
    data-testid="task-monitor"
  >
    <div class="monitor-header">
      <div>
        <h4>任务监控摘要</h4>
        <p>{{ monitorHealth.message }}</p>
      </div>
      <span class="monitor-health" :class="monitorHealth.level">{{
        monitorHealth.label
      }}</span>
    </div>

    <TaskMonitorMetrics :metrics="metrics" />

    <TaskMonitorAttentionList
      v-if="attentionRows.length > 0"
      :rows="attentionRows"
      @open-task-detail="$emit('open-task-detail', $event)"
    />
  </div>
</template>

<script setup>
import TaskMonitorAttentionList from "./TaskMonitorAttentionList.vue";
import TaskMonitorMetrics from "./TaskMonitorMetrics.vue";

defineProps({
  monitorHealth: {
    type: Object,
    required: true,
  },
  metrics: {
    type: Array,
    default: () => [],
  },
  attentionRows: {
    type: Array,
    default: () => [],
  },
});

defineEmits(["open-task-detail"]);
</script>

<style scoped>
.task-monitor {
  display: grid;
  gap: 10px;
  margin-bottom: 14px;
  padding: 12px;
  border: 1px solid rgba(212, 168, 67, 0.22);
  border-radius: 6px;
  background: rgba(212, 168, 67, 0.06);
}
.task-monitor.error {
  border-color: rgba(244, 67, 54, 0.34);
  background: rgba(244, 67, 54, 0.07);
}
.task-monitor.warning {
  border-color: rgba(255, 193, 7, 0.32);
  background: rgba(255, 193, 7, 0.07);
}
.task-monitor.active {
  border-color: rgba(76, 175, 80, 0.28);
  background: rgba(76, 175, 80, 0.06);
}
.monitor-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
}
.monitor-header h4 {
  margin: 0 0 4px 0;
  color: var(--gold-light);
  font-size: 14px;
}
.monitor-header p {
  margin: 0;
  color: var(--ink-light);
  font-size: 12px;
}
.monitor-health {
  padding: 3px 9px;
  border-radius: 12px;
  color: var(--paper-white);
  background: rgba(255, 255, 255, 0.12);
  font-size: 12px;
  white-space: nowrap;
}
.monitor-health.error {
  color: #ff9b9b;
  background: rgba(244, 67, 54, 0.18);
}
.monitor-health.warning {
  color: #ffc107;
  background: rgba(255, 193, 7, 0.16);
}
.monitor-health.active {
  color: #8fe28f;
  background: rgba(76, 175, 80, 0.16);
}
.monitor-health.ok {
  color: #90caf9;
  background: rgba(33, 150, 243, 0.16);
}
@media (max-width: 760px) {
  .monitor-header {
    display: grid;
    grid-template-columns: 1fr;
    align-items: flex-start;
  }
}
</style>
