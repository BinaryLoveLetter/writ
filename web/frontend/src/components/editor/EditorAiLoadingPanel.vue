<template>
  <div v-if="aiLoading" class="ai-loading">
    <div class="loading-gothic"></div>
    <p>{{ loadingText }}</p>
    <div v-if="streamProgress > 0" class="stream-progress">
      <div class="progress-bar">
        <div class="progress-fill" :style="{ width: progressWidth }"></div>
      </div>
      <span class="progress-text">已生成 {{ streamProgress }} 字</span>
    </div>
  </div>
</template>

<script setup>
import { computed } from "vue";

const props = defineProps({
  aiLoading: {
    type: Boolean,
    default: false,
  },
  loadingText: {
    type: String,
    default: "AI思考中...",
  },
  streamProgress: {
    type: Number,
    default: 0,
  },
});

const progressWidth = computed(
  () => `${Math.min(props.streamProgress / 30, 100)}%`,
);
</script>

<style scoped>
.ai-loading {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
  padding: 20px;
}

.ai-loading p {
  color: var(--ink-light);
  font-size: 14px;
}

.stream-progress {
  width: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
}

.progress-bar {
  width: 100%;
  height: 4px;
  background: var(--bg-tertiary);
  border-radius: 2px;
  overflow: hidden;
}

.progress-fill {
  height: 100%;
  background: linear-gradient(90deg, var(--cinnabar), var(--gold-accent));
  border-radius: 2px;
  transition: width 0.3s ease;
}

.progress-text {
  color: var(--gold-accent);
  font-size: 12px;
}
</style>
