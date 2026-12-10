<template>
  <div class="two-col">
    <div class="section gothic-card">
      <div class="section-header">
        <h3 class="cinnabar-text">📝 最近创作</h3>
        <router-link to="/novels" class="link-more">查看全部 →</router-link>
      </div>
      <div
        v-if="recentNovels.length === 0 && !novelsLoading"
        class="empty-hint"
      >
        还没有小说，<router-link to="/novels">点击创建</router-link>
      </div>
      <div v-else-if="novelsLoading" class="skeleton-list">
        <div v-for="i in 3" :key="i" class="skeleton-item">
          <div class="skeleton-line skeleton-line-title"></div>
          <div class="skeleton-line skeleton-line-short"></div>
        </div>
      </div>
      <div v-else class="novel-list">
        <div v-for="novel in recentNovels" :key="novel.id" class="novel-item">
          <div class="novel-item-info" @click="$emit('open-novel', novel.id)">
            <h4>{{ novel.title }}</h4>
            <div class="novel-item-meta">
              <span class="imperial-badge">{{ novel.genre || "未分类" }}</span>
              <span v-if="novel.chapter_count" class="gold-badge"
                >📜 {{ novel.chapter_count }}章</span
              >
              <span v-if="novel.total_words" class="gold-badge"
                >✍️ {{ novel.total_words }}字</span
              >
            </div>
          </div>
          <div class="novel-item-actions">
            <button
              class="quick-edit-btn"
              title="继续编辑"
              @click.stop="$emit('open-editor', novel.id)"
            >
              ✍️
            </button>
            <span
              class="novel-item-arrow"
              @click="$emit('open-novel', novel.id)"
              >→</span
            >
          </div>
        </div>
      </div>
    </div>

    <div class="section gothic-card">
      <div class="section-header">
        <h3 class="cinnabar-text">📖 参考作品</h3>
        <router-link to="/references" class="link-more">查看全部 →</router-link>
      </div>
      <div v-if="recentRefs.length === 0" class="empty-hint">
        还没有参考，<router-link to="/references">点击上传</router-link>
      </div>
      <div v-else class="ref-list">
        <div
          v-for="reference in recentRefs"
          :key="reference.id"
          class="ref-item"
          @click="$emit('open-references')"
        >
          <div class="ref-item-info">
            <h4>{{ reference.title }}</h4>
            <span class="ref-meta"
              >{{ reference.author || "匿名" }} ·
              {{
                reference.word_count
                  ? (reference.word_count / 10000).toFixed(1) + "万字"
                  : ""
              }}</span
            >
          </div>
          <span class="ref-item-arrow">→</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
defineProps({
  recentNovels: {
    type: Array,
    default: () => [],
  },
  recentRefs: {
    type: Array,
    default: () => [],
  },
  novelsLoading: {
    type: Boolean,
    default: false,
  },
});

defineEmits(["open-novel", "open-editor", "open-references"]);
</script>

<style scoped>
.two-col {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
}

.section {
  padding: 20px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--border-ink);
}

.section-header h3 {
  margin: 0;
  font-size: 16px;
  letter-spacing: 2px;
}

.link-more {
  color: var(--ink-light);
  font-size: 12px;
  text-decoration: none;
  letter-spacing: 1px;
  transition: color 0.2s;
}

.link-more:hover {
  color: var(--gold-accent);
}

.empty-hint {
  text-align: center;
  padding: 30px;
  color: var(--ink-light);
  font-size: 13px;
  letter-spacing: 1px;
}

.empty-hint a {
  color: var(--gold-accent);
  text-decoration: none;
}

.skeleton-list {
  padding: 10px 0;
}

.skeleton-item {
  padding: 12px 0;
  border-bottom: 1px solid var(--border-subtle);
}

.skeleton-line {
  background: linear-gradient(
    90deg,
    var(--border-subtle) 25%,
    var(--bg-secondary) 50%,
    var(--border-subtle) 75%
  );
  background-size: 200% 100%;
  animation: skeleton-shimmer 1.5s infinite;
  border-radius: 4px;
  height: 16px;
  margin-bottom: 8px;
}

.skeleton-line-title {
  width: 60%;
  height: 20px;
}

.skeleton-line-short {
  width: 40%;
  height: 12px;
}

@keyframes skeleton-shimmer {
  0% {
    background-position: 200% 0;
  }
  100% {
    background-position: -200% 0;
  }
}

.novel-list,
.ref-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.novel-item,
.ref-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 14px;
  background: rgba(0, 0, 0, 0.25);
  border: 1px solid transparent;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.3s;
}

.novel-item:hover,
.ref-item:hover {
  border-color: var(--border-gold);
  background: rgba(212, 168, 67, 0.04);
  box-shadow: inset 0 0 12px rgba(212, 168, 67, 0.03);
}

.novel-item h4,
.ref-item h4 {
  margin: 0 0 6px;
  color: var(--paper-white);
  font-size: 14px;
  letter-spacing: 1px;
}

.novel-item-meta,
.ref-meta {
  display: flex;
  gap: 6px;
  font-size: 12px;
  color: var(--ink-light);
  flex-wrap: wrap;
}

.novel-item-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.quick-edit-btn {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: rgba(212, 168, 67, 0.08);
  border: 1px solid var(--border-gold);
  color: var(--gold-accent);
  font-size: 14px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.3s;
  opacity: 0;
  transform: scale(0.8);
}

.novel-item:hover .quick-edit-btn {
  opacity: 1;
  transform: scale(1);
}

.quick-edit-btn:hover {
  background: rgba(212, 168, 67, 0.2);
  box-shadow: 0 2px 8px rgba(212, 168, 67, 0.15);
}

.novel-item-arrow,
.ref-item-arrow {
  color: var(--ink-medium);
  font-size: 16px;
  transition: all 0.3s;
}

.novel-item:hover .novel-item-arrow,
.ref-item:hover .ref-item-arrow {
  color: var(--gold-accent);
  transform: translateX(3px);
}

@media (max-width: 768px) {
  .two-col {
    grid-template-columns: 1fr;
  }
}
</style>
