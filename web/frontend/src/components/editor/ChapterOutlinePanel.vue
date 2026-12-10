<template>
  <aside
    class="outline-panel gothic-card"
    :class="{ 'mobile-show': mobileTab === 'chapters' }"
  >
    <h3>📋 章节列表</h3>
    <div v-if="chapters.length === 0" class="empty-chapters">暂无章节</div>
    <div v-else class="chapter-nav">
      <div
        v-for="(chapter, index) in chapters"
        :key="chapter.id"
        class="chapter-nav-item"
        :class="{
          active: currentChapterId === chapter.id,
          dragging: dragIndex === index,
          'drag-over': dragOverIndex === index,
        }"
        draggable="true"
        @click="$emit('switch-chapter', chapter)"
        @dragstart="$emit('drag-start', $event, index)"
        @dragover.prevent="$emit('drag-over', $event, index)"
        @dragleave="$emit('drag-leave')"
        @drop="$emit('drop', $event, index)"
        @dragend="$emit('drag-end')"
      >
        <span class="ch-drag">⠿</span>
        <span class="ch-num">#{{ chapter.chapter_number }}</span>
        <span class="ch-title">{{ chapter.title || "未命名" }}</span>
        <span class="ch-words">{{ chapter.word_count || 0 }}字</span>
      </div>
    </div>
    <button
      class="btn-gothic btn-small create-chapter-button"
      aria-label="新建章节"
      @click="$emit('create-chapter')"
    >
      ➕ 新建章节
    </button>
  </aside>
</template>

<script setup>
defineProps({
  chapters: { type: Array, required: true },
  currentChapterId: { type: String, default: "" },
  mobileTab: { type: String, default: "editor" },
  dragIndex: { type: Number, default: -1 },
  dragOverIndex: { type: Number, default: -1 },
});

defineEmits([
  "switch-chapter",
  "create-chapter",
  "drag-start",
  "drag-over",
  "drag-leave",
  "drop",
  "drag-end",
]);
</script>

<style scoped>
.outline-panel {
  height: fit-content;
  max-height: 80vh;
  overflow-y: auto;
  padding: 16px;
}

.outline-panel h3 {
  color: var(--cinnabar);
  margin-bottom: 12px;
  font-size: 15px;
  letter-spacing: 1px;
}

.empty-chapters {
  text-align: center;
  padding: 20px;
  color: var(--ink-medium);
  font-size: 13px;
}

.chapter-nav {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.chapter-nav-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 10px;
  background: var(--bg-tertiary);
  border-left: 3px solid var(--border-gold);
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.2s;
  font-size: 13px;
}

.chapter-nav-item:hover {
  background: var(--bg-secondary);
  border-left-color: var(--gold-accent);
  transform: translateX(3px);
}

.chapter-nav-item.active {
  border-left-color: var(--cinnabar);
  background: rgba(194, 58, 43, 0.15);
}

.chapter-nav-item.dragging {
  opacity: 0.4;
  transform: scale(0.95);
}

.chapter-nav-item.drag-over {
  border-top: 2px solid var(--gold-accent);
}

.ch-drag {
  color: var(--ink-medium);
  font-size: 12px;
  cursor: grab;
  flex-shrink: 0;
  opacity: 0.5;
  transition: opacity 0.2s;
}

.chapter-nav-item:hover .ch-drag {
  opacity: 1;
}

.ch-num {
  color: var(--ink-light);
  font-size: 11px;
  flex-shrink: 0;
}

.ch-title {
  flex: 1;
  color: var(--paper-white);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.ch-words {
  color: var(--ink-light);
  font-size: 11px;
  flex-shrink: 0;
}

.create-chapter-button {
  margin-top: 12px;
  width: 100%;
}

@media (max-width: 1200px) {
  .outline-panel {
    display: none;
  }

  .outline-panel.mobile-show {
    display: block;
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    bottom: 60px;
    z-index: 200;
    max-height: none;
    border-radius: 0;
    overflow-y: auto;
  }
}
</style>
