<template>
  <div class="chapter-sidebar">
    <div class="chapter-sidebar-header">
      <span>📋 目录</span>
      <span class="chapter-count">{{ chapterList.length }}章</span>
    </div>
    <div v-if="chapterLoading" class="chapter-loading">⏳ 加载目录...</div>
    <div v-else class="chapter-list">
      <div
        v-for="chapter in chapterList"
        :key="chapter.index"
        :class="[
          'chapter-item',
          { active: currentChapterIndex === chapter.index },
        ]"
        :title="chapter.title"
        @click="$emit('jump-to-chapter', chapter.index)"
      >
        <span class="chapter-index">{{ chapter.index + 1 }}</span>
        <span class="chapter-title">{{ chapter.title }}</span>
      </div>
    </div>
  </div>
</template>

<script setup>
defineProps({
  chapterList: { type: Array, default: () => [] },
  chapterLoading: { type: Boolean, default: false },
  currentChapterIndex: { type: Number, default: -1 },
});

defineEmits(["jump-to-chapter"]);
</script>

<style scoped>
.chapter-sidebar {
  width: 220px;
  min-width: 220px;
  border-right: 1px solid var(--border-gold);
  display: flex;
  flex-direction: column;
  background: rgba(0, 0, 0, 0.15);
  flex-shrink: 0;
}

.chapter-sidebar-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 12px;
  border-bottom: 1px solid var(--border-gold);
  color: var(--gold-light);
  font-size: 13px;
  font-weight: bold;
}

.chapter-count {
  font-size: 11px;
  color: var(--ink-light);
  font-weight: normal;
}

.chapter-loading {
  text-align: center;
  padding: 20px;
  color: var(--ink-light);
}

.chapter-list {
  overflow-y: auto;
  flex: 1;
}

.chapter-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  cursor: pointer;
  border-bottom: 1px solid rgba(255, 255, 255, 0.03);
  transition: background 0.15s;
  font-size: 12px;
  color: var(--ink-light);
}

.chapter-item:hover {
  background: rgba(212, 168, 67, 0.08);
  color: var(--paper-white);
}

.chapter-item.active {
  background: rgba(212, 168, 67, 0.15);
  color: var(--gold-light);
  border-left: 2px solid var(--gold-accent);
}

.chapter-index {
  font-size: 10px;
  color: var(--ink-light);
  min-width: 24px;
  text-align: right;
  opacity: 0.5;
}

.chapter-item.active .chapter-index {
  color: var(--gold-light);
  opacity: 1;
}

.chapter-title {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  flex: 1;
}
</style>
