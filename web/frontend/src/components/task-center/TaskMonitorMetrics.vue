<template>
  <div class="monitor-metrics">
    <div v-for="metric in metrics" :key="metric.key">
      <strong>{{ metric.value }}</strong
      ><span>{{ metric.label }}</span>
    </div>
  </div>
</template>

<script setup>
defineProps({
  metrics: {
    type: Array,
    default: () => [],
  },
});
</script>

<style scoped>
.monitor-metrics {
  display: flex;
  flex-wrap: wrap;
  gap: 14px;
  color: var(--ink-light);
}
.monitor-metrics div {
  display: inline-flex;
  align-items: baseline;
  gap: 5px;
  min-width: 70px;
}
.monitor-metrics strong {
  color: var(--paper-white);
  font-size: 18px;
}
.monitor-metrics span {
  font-size: 12px;
}
</style>
