<template>
  <div class="novel-focus">
    <div class="focus-title-row">
      <span class="focus-label">当前作品</span>
      <select
        :value="selectedNovelId"
        data-testid="workspace-novel-select"
        @change="$emit('update:selectedNovelId', $event.target.value)"
      >
        <option v-for="novel in novels" :key="novel.id" :value="novel.id">
          {{ novel.title }}
        </option>
      </select>
    </div>

    <div v-if="selectedNovel" class="focus-summary">
      <h4>{{ selectedNovel.title }}</h4>
      <div class="focus-meta">
        <span>{{ selectedNovel.genre || "未分类" }}</span>
        <span>{{ selectedNovel.chapter_count || 0 }} 章</span>
        <span>{{ formatWords(selectedNovel.total_words || 0) }}</span>
      </div>
    </div>

    <div class="workspace-actions">
      <button
        class="btn-gothic btn-small btn-primary"
        data-testid="workspace-open-novel"
        @click="$emit('open-novel')"
      >
        打开作品
      </button>
      <button
        class="btn-gothic btn-small"
        data-testid="workspace-open-editor"
        @click="$emit('open-editor')"
      >
        继续编辑
      </button>
      <button
        class="btn-gothic btn-small"
        data-testid="workspace-start-generation"
        @click="$emit('start-generation')"
      >
        一键生成
      </button>
    </div>
  </div>
</template>

<script setup>
import { formatWords } from "../../utils/productWorkspaceView";

defineProps({
  novels: { type: Array, required: true },
  selectedNovel: { type: Object, default: null },
  selectedNovelId: { type: String, default: "" },
});

defineEmits([
  "update:selectedNovelId",
  "open-novel",
  "open-editor",
  "start-generation",
]);
</script>

<style scoped>
.novel-focus {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.focus-title-row,
.workspace-actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 8px;
  align-items: center;
}

.focus-label {
  color: var(--gold-light);
  font-size: 12px;
  text-transform: uppercase;
  letter-spacing: 0;
}

select {
  min-width: 160px;
  padding: 7px 9px;
  color: var(--ink-primary);
  background: rgba(0, 0, 0, 0.18);
  border: 1px solid rgba(212, 168, 67, 0.25);
  border-radius: 4px;
}

.focus-summary h4 {
  margin: 0 0 6px;
  color: var(--paper-white);
  font-size: 18px;
}

.focus-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  color: var(--ink-light);
  font-size: 12px;
}

.workspace-actions {
  justify-content: flex-start;
}
</style>
