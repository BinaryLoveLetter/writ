<template>
  <div class="novel-grid">
    <div
      v-for="novel in novels"
      :key="novel.id"
      class="novel-card gothic-card"
      data-testid="novel-card"
      @click="$emit('view', novel)"
    >
      <h3 class="cinnabar-text">{{ novel.title }}</h3>
      <p class="novel-author">作者: {{ novel.author || "未设置" }}</p>
      <div class="novel-meta">
        <div class="genre-tags-display">
          <span
            v-for="(genre, index) in getGenreList(novel.genre)"
            :key="index"
            class="genre-tag-small"
          >
            {{ genre }}
          </span>
        </div>
        <span class="date">{{ formatDate(novel.created_at) }}</span>
      </div>
      <div class="card-actions" @click.stop>
        <button
          class="btn-small"
          aria-label="编辑小说"
          @click="$emit('edit', novel)"
        >
          ✏️ 编辑
        </button>
        <button
          class="btn-small btn-delete"
          aria-label="删除小说"
          @click="$emit('delete', novel)"
        >
          🗑️ 删除
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { formatDate } from "../../utils/constants";

defineProps({
  novels: {
    type: Array,
    required: true,
  },
});

defineEmits(["delete", "edit", "view"]);

function getGenreList(genreStr) {
  if (!genreStr) return [];
  return genreStr
    .split(",")
    .map((g) => g.trim())
    .filter((g) => g);
}
</script>

<style scoped>
.novel-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 20px;
}

.novel-card {
  cursor: pointer;
  transition: all 0.3s;
  position: relative;
}

.novel-card:hover {
  transform: translateY(-5px);
  box-shadow:
    0 10px 30px rgba(194, 58, 43, 0.25),
    0 0 1px var(--gold-accent);
}

.cinnabar-text {
  color: var(--cinnabar);
  letter-spacing: 1px;
  margin-bottom: 10px;
}

.novel-author {
  color: var(--ink-light);
  font-size: 14px;
  margin-bottom: 15px;
}

.novel-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 15px;
}

.genre-tags-display {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  flex: 1;
}

.genre-tag-small {
  padding: 2px 8px;
  background: var(--cinnabar-dark);
  color: var(--paper-light);
  border-radius: 3px;
  font-size: 11px;
}

.date {
  color: var(--ink-medium);
  font-size: 12px;
}

.card-actions {
  display: flex;
  gap: 10px;
  padding-top: 15px;
  border-top: 1px solid var(--border-ink);
}

.btn-small {
  flex: 1;
  padding: 8px 12px;
  background: var(--bg-tertiary);
  border: 1px solid var(--border-gold);
  color: var(--ink-light);
  border-radius: 4px;
  cursor: pointer;
  font-size: 13px;
  transition: all 0.3s;
}

.btn-small:hover {
  background: var(--cinnabar-dark);
  color: var(--paper-light);
  border-color: var(--cinnabar);
}

.btn-delete:hover {
  background: var(--cinnabar-dark);
  border-color: var(--cinnabar-glow);
}
</style>
