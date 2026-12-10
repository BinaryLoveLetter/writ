<template>
  <div class="preview-header">
    <h3>📖 {{ reference?.title }}</h3>
    <div class="preview-header-actions">
      <button
        class="toggle-chapters-btn"
        :title="showChapterList ? '隐藏目录' : '显示目录'"
        @click="$emit('toggle-chapter-list')"
      >
        📋
      </button>
      <button class="close-btn" aria-label="关闭预览" @click="$emit('close')">
        ×
      </button>
    </div>
  </div>

  <div class="preview-meta">
    <span v-if="reference?.author">✍️ {{ reference.author }}</span>
    <span v-if="reference?.word_count">📝 {{ referenceWordCount }}万字</span>
    <span v-if="reference?.chapter_count">
      📖 {{ reference.chapter_count }}章
    </span>
    <span v-if="reference?.plot_types">📚 {{ reference.plot_types }}</span>
  </div>
</template>

<script setup>
import { computed } from "vue";

const props = defineProps({
  reference: { type: Object, default: null },
  showChapterList: { type: Boolean, default: false },
});

defineEmits(["close", "toggle-chapter-list"]);

const referenceWordCount = computed(() =>
  ((props.reference?.word_count || 0) / 10000).toFixed(1),
);
</script>

<style scoped>
.preview-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
  padding-bottom: 10px;
  border-bottom: 1px solid var(--border-gold);
  flex-shrink: 0;
}

.preview-header h3 {
  color: var(--cinnabar);
  margin: 0;
  letter-spacing: 1px;
  font-size: 16px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  flex: 1;
}

.preview-header-actions {
  display: flex;
  gap: 8px;
  align-items: center;
  flex-shrink: 0;
}

.toggle-chapters-btn {
  background: none;
  border: 1px solid var(--border-gold);
  color: var(--ink-light);
  font-size: 16px;
  cursor: pointer;
  padding: 2px 8px;
  border-radius: 4px;
  transition: all 0.2s;
}

.toggle-chapters-btn:hover {
  border-color: var(--gold-light);
  color: var(--gold-light);
}

.close-btn {
  background: none;
  border: none;
  color: var(--ink-light);
  font-size: 28px;
  cursor: pointer;
  line-height: 1;
}

.close-btn:hover {
  color: var(--cinnabar);
}

.preview-meta {
  display: flex;
  gap: 16px;
  flex-wrap: wrap;
  margin-bottom: 12px;
  color: var(--ink-light);
  font-size: 12px;
  flex-shrink: 0;
}
</style>
