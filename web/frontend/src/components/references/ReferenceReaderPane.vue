<template>
  <div class="reader-main">
    <div v-if="currentChapterTitle" class="current-chapter-title">
      {{ currentChapterTitle }}
    </div>
    <div ref="contentRef" class="preview-content" @scroll="handleScroll">
      <div v-if="previewLoading" class="preview-loading">⏳ 加载中...</div>
      <pre v-else>{{ previewText || "暂无内容" }}</pre>
      <div v-if="previewLoadingMore" class="preview-loading-more">
        ⏳ 加载更多...
      </div>
    </div>

    <div class="reader-nav">
      <button
        class="btn-gothic btn-small"
        :disabled="currentChapterIndex <= 0 || previewLoading"
        @click="$emit('previous-chapter')"
      >
        ⬅ 上一章
      </button>
      <span v-if="chapterList.length > 0" class="reader-progress">
        {{ currentChapterIndex + 1 }} / {{ chapterList.length }}
      </span>
      <span v-else-if="previewTotalLength > 0" class="reader-progress">
        已读 {{ readProgress.toLocaleString() }} /
        {{ previewTotalLength.toLocaleString() }} 字
      </span>
      <button
        class="btn-gothic btn-small"
        :disabled="!hasNextChapter || previewLoading"
        @click="$emit('next-chapter')"
      >
        下一章 ➡
      </button>
    </div>
  </div>
</template>

<script setup>
import { computed, ref } from "vue";

const props = defineProps({
  chapterList: { type: Array, default: () => [] },
  currentChapterIndex: { type: Number, default: -1 },
  currentChapterTitle: { type: String, default: "" },
  previewLoading: { type: Boolean, default: false },
  previewText: { type: String, default: "" },
  previewLoadingMore: { type: Boolean, default: false },
  previewOffset: { type: Number, default: 0 },
  previewTotalLength: { type: Number, default: 0 },
  hasNextChapter: { type: Boolean, default: false },
});

const emit = defineEmits(["next-chapter", "previous-chapter", "reader-scroll"]);

const contentRef = ref(null);

const readProgress = computed(() =>
  Math.min(
    props.previewOffset + props.previewText.length,
    props.previewTotalLength,
  ),
);

function handleScroll() {
  emit("reader-scroll", contentRef.value);
}

function scrollContentToTop() {
  if (contentRef.value) {
    contentRef.value.scrollTop = 0;
  }
}

defineExpose({
  scrollContentToTop,
});
</script>

<style scoped>
.reader-main {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
  min-height: 0;
}

.current-chapter-title {
  text-align: center;
  padding: 8px 16px;
  color: var(--gold-light);
  font-size: 15px;
  font-weight: bold;
  letter-spacing: 2px;
  border-bottom: 1px solid rgba(212, 168, 67, 0.2);
  flex-shrink: 0;
  background: rgba(212, 168, 67, 0.05);
}

.preview-content {
  background: var(--bg-dark);
  border: 1px solid var(--border-gold);
  border-radius: 4px;
  padding: 20px;
  flex: 1;
  overflow-y: auto;
  min-height: 0;
}

.preview-content pre {
  white-space: pre-wrap;
  word-wrap: break-word;
  font-family: inherit;
  font-size: 14px;
  line-height: 1.8;
  color: var(--paper-white);
  margin: 0;
}

.preview-loading {
  text-align: center;
  padding: 40px;
  color: var(--ink-light);
  font-size: 16px;
}

.preview-loading-more {
  text-align: center;
  padding: 12px;
  color: var(--ink-light);
  font-size: 13px;
}

.reader-nav {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 20px;
  padding: 12px 0 0;
  border-top: 1px solid var(--border-gold);
  margin-top: 12px;
  flex-shrink: 0;
}

.reader-progress {
  color: var(--gold-light);
  font-size: 12px;
  background: rgba(212, 168, 67, 0.1);
  padding: 4px 12px;
  border-radius: 3px;
}
</style>
