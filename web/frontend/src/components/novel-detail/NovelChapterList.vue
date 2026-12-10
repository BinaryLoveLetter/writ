<template>
  <div class="chapter-list">
    <div
      v-for="chapter in displayedChapters"
      :key="chapter.id"
      class="chapter-item"
      data-testid="chapter-item"
      @click="$emit('open-chapter', chapter)"
    >
      <div class="chapter-number">#{{ chapter.chapter_number }}</div>
      <div class="chapter-content">
        <h4>{{ chapter.title }}</h4>
        <p class="chapter-preview">
          {{ chapter.content?.substring(0, 100) || "暂无内容" }}...
        </p>
        <div class="chapter-meta">
          <span>字数: {{ chapter.word_count || 0 }}</span>
          <span>更新: {{ formatDate(chapter.updated_at) }}</span>
        </div>
      </div>
      <div class="chapter-actions">
        <button
          class="btn-icon"
          title="编辑"
          aria-label="编辑章节"
          @click.stop="$emit('edit-chapter', chapter)"
        >
          ✏️
        </button>
        <button
          class="btn-icon"
          title="删除"
          aria-label="删除章节"
          @click.stop="$emit('delete-chapter', chapter)"
        >
          🗑️
        </button>
      </div>
    </div>
    <button
      v-if="chapters.length > chapterDisplayCount"
      class="btn-gothic btn-small load-more-btn"
      aria-label="加载更多章节"
      @click="$emit('load-more-chapters')"
    >
      📖 加载更多（剩余 {{ chapters.length - chapterDisplayCount }} 章）
    </button>
  </div>
</template>

<script setup>
defineProps({
  chapters: { type: Array, default: () => [] },
  displayedChapters: { type: Array, default: () => [] },
  chapterDisplayCount: { type: Number, default: 20 },
  formatDate: { type: Function, required: true },
});

defineEmits([
  "open-chapter",
  "edit-chapter",
  "delete-chapter",
  "load-more-chapters",
]);
</script>

<style scoped>
.chapter-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.chapter-item {
  display: flex;
  gap: 15px;
  padding: 15px;
  background: var(--bg-tertiary);
  border: 1px solid var(--border-cinnabar);
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.3s;
}

.chapter-item:hover {
  border-color: var(--cinnabar);
  transform: translateX(5px);
  box-shadow: var(--shadow-cinnabar);
}

.chapter-number {
  flex-shrink: 0;
  width: 40px;
  height: 40px;
  background: var(--cinnabar-dark);
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: bold;
  color: var(--paper-white);
}

.chapter-content {
  flex: 1;
}

.chapter-content h4 {
  margin: 0 0 5px 0;
  color: var(--paper-white);
}

.chapter-preview {
  color: var(--ink-medium);
  font-size: 13px;
  margin: 0 0 8px 0;
  line-height: 1.5;
}

.chapter-meta {
  display: flex;
  gap: 15px;
  font-size: 12px;
  color: var(--ink-light);
}

.chapter-actions {
  display: flex;
  gap: 5px;
}

.btn-icon {
  background: transparent;
  border: none;
  cursor: pointer;
  font-size: 16px;
  padding: 5px;
  border-radius: 4px;
  transition: background 0.2s;
}

.btn-icon:hover {
  background: rgba(184, 50, 40, 0.2);
}

.load-more-btn {
  display: block;
  width: 100%;
  margin-top: 12px;
  text-align: center;
}
</style>
