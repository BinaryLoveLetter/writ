<template>
  <div class="task-progress">
    <div
      class="task-progress-fill"
      :style="{ width: normalizedProgress(task) + '%' }"
    ></div>
    <span>{{ normalizedProgress(task).toFixed(1) }}%</span>
  </div>
</template>

<script setup>
import { normalizedProgress } from "../../utils/taskCenter";

defineProps({
  task: {
    type: Object,
    required: true,
  },
});
</script>

<style scoped>
.task-progress {
  position: relative;
  height: 24px;
  border: 1px solid var(--border-gold);
  border-radius: 4px;
  overflow: hidden;
  background: var(--bg-dark);
  margin-bottom: 10px;
}

.task-progress-fill {
  height: 100%;
  background: linear-gradient(90deg, var(--cinnabar-dark), var(--cinnabar));
}

.task-progress span {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  color: white;
  text-shadow: 0 1px 2px #000;
}
</style>
