<template>
  <div id="section-chapters" class="section gothic-card">
    <div class="section-header">
      <div class="tab-group">
        <button
          class="tab-btn"
          :class="{ active: activeTab === 'chapters' }"
          @click="$emit('update:active-tab', 'chapters')"
        >
          📜 章节
        </button>
        <button
          class="tab-btn"
          :class="{ active: activeTab === 'outlines' }"
          @click="
            $emit('update:active-tab', 'outlines');
            $emit('load-outlines');
          "
        >
          📋 大纲
        </button>
      </div>
      <div>
        <button
          v-if="activeTab === 'chapters'"
          class="btn-gothic btn-small"
          data-testid="create-chapter"
          aria-label="新建章节"
          @click="$emit('create-new-chapter')"
        >
          ➕ 新建章节
        </button>
        <button
          v-if="activeTab === 'outlines'"
          class="btn-gothic btn-small"
          aria-label="添加大纲"
          @click="$emit('add-outline-row')"
        >
          ➕ 添加大纲
        </button>
      </div>
    </div>

    <template v-if="activeTab === 'chapters'">
      <div v-if="chapters.length === 0" class="empty-hint">
        <p>暂无章节，点击"新建章节"或"生成下一章"开始创作</p>
      </div>

      <NovelChapterList
        v-else
        :chapters="chapters"
        :displayed-chapters="displayedChapters"
        :chapter-display-count="chapterDisplayCount"
        :format-date="formatDate"
        @open-chapter="$emit('open-chapter', $event)"
        @edit-chapter="$emit('edit-chapter', $event)"
        @delete-chapter="$emit('delete-chapter', $event)"
        @load-more-chapters="$emit('load-more-chapters')"
      />
    </template>

    <template v-if="activeTab === 'outlines'">
      <div v-if="outlines.length === 0" class="empty-hint">
        <p>暂无大纲，点击"添加大纲"为章节规划内容走向</p>
      </div>
      <NovelOutlineList
        v-else
        :outlines="outlines"
        @update:outline-field="$emit('update:outline-field', $event)"
        @save-outline="$emit('save-outline', $event)"
        @delete-outline="$emit('delete-outline', $event)"
      />
    </template>
  </div>
</template>

<script setup>
import NovelChapterList from "./NovelChapterList.vue";
import NovelOutlineList from "./NovelOutlineList.vue";

defineProps({
  activeTab: { type: String, default: "chapters" },
  chapters: { type: Array, default: () => [] },
  displayedChapters: { type: Array, default: () => [] },
  chapterDisplayCount: { type: Number, default: 20 },
  outlines: { type: Array, default: () => [] },
  formatDate: { type: Function, required: true },
});

defineEmits([
  "update:active-tab",
  "load-outlines",
  "create-new-chapter",
  "add-outline-row",
  "open-chapter",
  "edit-chapter",
  "delete-chapter",
  "load-more-chapters",
  "update:outline-field",
  "save-outline",
  "delete-outline",
]);
</script>

<style scoped>
.section {
  margin-bottom: 20px;
  padding: 25px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.empty-hint {
  text-align: center;
  padding: 40px;
  color: var(--ink-medium);
  border: 2px dashed var(--border-cinnabar);
  border-radius: 8px;
}

.tab-group {
  display: flex;
  gap: 0;
  border-bottom: 2px solid rgba(255, 255, 255, 0.1);
}

.tab-btn {
  padding: 8px 18px;
  background: transparent;
  border: none;
  color: var(--ink-light);
  cursor: pointer;
  border-bottom: 2px solid transparent;
  margin-bottom: -2px;
  transition: all 0.2s;
  font-family: var(--font-primary);
}

.tab-btn:hover {
  color: var(--paper-white);
  background: rgba(255, 255, 255, 0.05);
}

.tab-btn.active {
  color: var(--cinnabar);
  border-bottom-color: var(--cinnabar);
}
</style>
