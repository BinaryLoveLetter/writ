<template>
  <div class="task-focus">
    <span class="focus-label">任务状态</span>
    <div class="task-metrics">
      <div>
        <strong>{{ activeTaskCount }}</strong>
        <span>进行中</span>
      </div>
      <div>
        <strong>{{ checkpointCount }}</strong>
        <span>可恢复</span>
      </div>
      <div>
        <strong>{{ failedTaskCount }}</strong>
        <span>异常</span>
      </div>
    </div>
    <p class="task-hint">{{ taskHint }}</p>
  </div>
</template>

<script setup>
defineProps({
  activeTaskCount: { type: Number, required: true },
  checkpointCount: { type: Number, required: true },
  failedTaskCount: { type: Number, required: true },
  taskHint: { type: String, required: true },
});
</script>

<style scoped>
.task-focus {
  display: grid;
  gap: 10px;
}

.focus-label {
  color: var(--gold-light);
  font-size: 12px;
  text-transform: uppercase;
  letter-spacing: 0;
}

.task-metrics {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8px;
}

.task-metrics div {
  padding: 10px;
  text-align: center;
  border: 1px solid rgba(212, 168, 67, 0.16);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.12);
}

.task-metrics strong {
  display: block;
  color: var(--paper-white);
  font-size: 20px;
}

.task-metrics span,
.task-hint {
  color: var(--ink-light);
  font-size: 12px;
}

.task-hint {
  margin: 0;
  line-height: 1.5;
}
</style>
