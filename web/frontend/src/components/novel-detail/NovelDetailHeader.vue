<template>
  <div class="novel-header gothic-card">
    <div class="novel-cover">
      <div class="cover-placeholder">💀</div>
    </div>

    <div class="novel-info">
      <h1 class="title-gothic" data-testid="novel-detail-title">
        {{ novel.title }}
      </h1>
      <div class="meta-tags">
        <template v-if="novel.genreArray && novel.genreArray.length > 0">
          <span
            v-for="(genre, idx) in novel.genreArray"
            :key="idx"
            class="tag genre"
          >
            {{ genre }}
          </span>
        </template>
        <span v-else class="tag genre">{{ novel.genre || "未分类" }}</span>
        <span class="tag author">作者: {{ novel.author || "未设置" }}</span>
        <span class="tag date">创建: {{ formatDate(novel.created_at) }}</span>
      </div>

      <p class="description">{{ novel.description || "暂无描述" }}</p>

      <NovelDetailActions
        :chapter-count="chapterCount"
        :generating-chapter="generatingChapter"
        :exporting-novel="exportingNovel"
        @enter-editor="$emit('enter-editor')"
        @generate-next-chapter="$emit('generate-next-chapter')"
        @open-full-generator="$emit('open-full-generator')"
        @edit-novel="$emit('edit-novel')"
        @delete-novel="$emit('delete-novel')"
        @export-novel="$emit('export-novel', $event)"
      />
    </div>
  </div>
</template>

<script setup>
import NovelDetailActions from "./NovelDetailActions.vue";

defineProps({
  novel: { type: Object, required: true },
  chapterCount: { type: Number, default: 0 },
  generatingChapter: { type: Boolean, default: false },
  exportingNovel: { type: Boolean, default: false },
  formatDate: { type: Function, required: true },
});

defineEmits([
  "enter-editor",
  "generate-next-chapter",
  "open-full-generator",
  "edit-novel",
  "delete-novel",
  "export-novel",
]);
</script>

<style scoped>
.novel-header {
  display: flex;
  gap: 30px;
  margin-bottom: 20px;
  padding: 30px;
}

.novel-cover {
  flex-shrink: 0;
}

.cover-placeholder {
  width: 150px;
  height: 200px;
  background: linear-gradient(135deg, var(--bg-secondary), var(--bg-tertiary));
  border: 2px solid var(--border-cinnabar);
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 64px;
}

.novel-info {
  flex: 1;
}

.novel-info h1 {
  margin-bottom: 15px;
  font-size: 32px;
}

.meta-tags {
  display: flex;
  gap: 10px;
  margin-bottom: 15px;
  flex-wrap: wrap;
}

.tag {
  padding: 4px 12px;
  border-radius: 4px;
  font-size: 13px;
  background: var(--bg-tertiary);
  border: 1px solid var(--border-cinnabar);
}

.tag.genre {
  background: rgba(184, 50, 40, 0.2);
  border-color: var(--cinnabar);
  color: var(--cinnabar);
}

.description {
  color: var(--ink-light);
  line-height: 1.8;
  margin-bottom: 20px;
}

@media (max-width: 768px) {
  .novel-header {
    flex-direction: column;
  }

  .cover-placeholder {
    width: 100%;
    height: 150px;
  }
}
</style>
