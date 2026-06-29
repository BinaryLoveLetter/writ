<template>
  <div class="checkpoint-item">
    <div>
      <p class="checkpoint-title">任务 {{ checkpoint.task_id }}</p>
      <p class="checkpoint-meta">
        已完成 {{ checkpoint.completed_chapters }} /
        {{ checkpoint.total_chapters }} 章
        <span v-if="checkpoint.saved_at">
          · {{ formatCheckpointTime(checkpoint.saved_at) }}</span
        >
      </p>
      <div class="checkpoint-detail-grid">
        <span>下一章：第 {{ nextChapter }} 章</span>
        <span>进度：{{ progressPercent }}%</span>
        <span v-if="failedChapters > 0">失败：{{ failedChapters }} 章</span>
        <span v-if="chapterLength">单章：{{ chapterLength }} 字</span>
        <span v-if="generationMode">模式：{{ generationMode }}</span>
      </div>
    </div>
    <button
      class="btn-gothic btn-small btn-primary"
      aria-label="恢复断点"
      @click="$emit('resume', checkpoint.task_id)"
    >
      恢复
    </button>
  </div>
</template>

<script setup>
import { computed } from "vue";

const props = defineProps({
  checkpoint: { type: Object, required: true },
  formatCheckpointTime: { type: Function, required: true },
});

defineEmits(["resume"]);

const completedChapters = computed(() =>
  Number(props.checkpoint.completed_chapters || 0),
);

const totalChapters = computed(() =>
  Number(props.checkpoint.total_chapters || 0),
);

const failedChapters = computed(() =>
  Number(props.checkpoint.failed_chapters || 0),
);

const nextChapter = computed(() =>
  Math.min(completedChapters.value + 1, totalChapters.value || 1),
);

const progressPercent = computed(() => {
  if (props.checkpoint.progress_percent != null) {
    return Math.round(Number(props.checkpoint.progress_percent) || 0);
  }
  if (!totalChapters.value) return 0;
  return Math.round((completedChapters.value / totalChapters.value) * 100);
});

const chapterLength = computed(
  () =>
    props.checkpoint.chapter_length ||
    props.checkpoint.config?.chapter_length ||
    null,
);

const generationMode = computed(() => {
  const sequential =
    props.checkpoint.sequential_generation ??
    props.checkpoint.config?.sequential_generation;
  if (sequential === true) return "顺序";
  if (sequential === false) return "并行";
  return "";
});
</script>

<style scoped>
.checkpoint-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  padding: 12px;
  border: 1px solid var(--border-ink);
  border-radius: 4px;
  background: rgba(0, 0, 0, 0.18);
}

.checkpoint-title {
  margin: 0 0 4px 0;
  color: var(--paper-white);
  font-size: 14px;
  word-break: break-all;
}

.checkpoint-meta {
  margin: 0;
  color: var(--ink-light);
  font-size: 13px;
}

.checkpoint-detail-grid {
  display: flex;
  flex-wrap: wrap;
  gap: 6px 10px;
  margin-top: 8px;
  color: var(--ink-medium);
  font-size: 12px;
}

.btn-gothic {
  padding: 10px 24px;
  background: var(--bg-dark);
  border: 1px solid var(--border-gold);
  border-radius: 4px;
  color: var(--paper-white);
  cursor: pointer;
  transition: all 0.3s;
  font-family: var(--font-primary);
  font-size: 14px;
  letter-spacing: 1px;
}

.btn-small {
  padding: 7px 14px;
  font-size: 13px;
}

.btn-gothic:hover:not(:disabled) {
  border-color: var(--gold-accent);
  color: var(--gold-light);
  background: rgba(212, 168, 67, 0.08);
  box-shadow: 0 0 10px rgba(212, 168, 67, 0.15);
}

.btn-primary {
  background: linear-gradient(135deg, var(--cinnabar-dark), var(--cinnabar));
  border-color: var(--cinnabar);
  color: white;
}

.btn-primary:hover:not(:disabled) {
  background: var(--cinnabar);
  box-shadow: 0 4px 16px rgba(194, 58, 43, 0.3);
}
</style>
