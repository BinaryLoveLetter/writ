<template>
  <div class="stats-row">
    <div
      class="stat-card gothic-card clickable"
      :class="{ expanded: showDetail }"
      @click="$emit('toggle-detail')"
    >
      <div class="stat-ornament">◈</div>
      <div class="stat-icon">✍️</div>
      <div class="stat-value gold-text">{{ totalWords }}</div>
      <div class="stat-label">
        总字数
        <span class="expand-hint">{{ showDetail ? "▲" : "▼" }}</span>
      </div>

      <transition name="slide">
        <div v-if="showDetail" class="words-detail" @click.stop>
          <div v-if="novelWordDetails.length === 0" class="words-empty">
            暂无作品
          </div>
          <div
            v-for="novel in novelWordDetails"
            :key="novel.id"
            class="novel-word-card"
            @click="$emit('open-novel', novel.id)"
          >
            <div class="nwc-header">
              <span class="nwc-title">{{ novel.title }}</span>
              <span class="nwc-genre">{{ novel.genre || "未分类" }}</span>
            </div>
            <div class="nwc-total">
              <span>{{ novel.chapter_count }} 章</span>
              <span class="nwc-total-words"
                >{{ novel.total_words.toLocaleString() }} 字</span
              >
            </div>
          </div>
        </div>
      </transition>
    </div>
  </div>
</template>

<script setup>
defineProps({
  totalWords: {
    type: [String, Number],
    default: 0,
  },
  showDetail: {
    type: Boolean,
    default: false,
  },
  novelWordDetails: {
    type: Array,
    default: () => [],
  },
});

defineEmits(["toggle-detail", "open-novel"]);
</script>

<style scoped>
.stats-row {
  display: grid;
  grid-template-columns: 1fr;
  gap: 16px;
  margin-bottom: 24px;
}

.stat-card {
  text-align: center;
  padding: 20px 12px;
  position: relative;
}

.stat-card.clickable {
  cursor: pointer;
  transition: all 0.3s;
}

.stat-card.clickable:hover {
  border-color: var(--gold-accent);
  box-shadow: 0 0 12px rgba(212, 168, 67, 0.1);
}

.stat-card.expanded {
  border-color: var(--gold-accent);
}

.expand-hint {
  font-size: 10px;
  color: var(--ink-light);
  margin-left: 4px;
}

.words-detail {
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid var(--border-ink);
  text-align: left;
  max-height: 500px;
  overflow-y: auto;
}

.words-empty {
  text-align: center;
  padding: 20px;
  color: var(--ink-light);
  font-size: 13px;
}

.novel-word-card {
  background: rgba(0, 0, 0, 0.3);
  border: 1px solid var(--border-ink);
  border-radius: 6px;
  padding: 14px 16px;
  margin-bottom: 10px;
  cursor: pointer;
  transition: all 0.3s;
}

.novel-word-card:hover {
  border-color: var(--border-gold);
  background: rgba(212, 168, 67, 0.04);
}

.nwc-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
}

.nwc-title {
  font-size: 15px;
  font-weight: 700;
  color: var(--paper-white);
  letter-spacing: 1px;
}

.nwc-genre {
  font-size: 11px;
  color: var(--ink-light);
  background: rgba(212, 168, 67, 0.1);
  padding: 2px 8px;
  border-radius: 3px;
  border: 1px solid var(--border-gold);
}

.nwc-total {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-top: 8px;
  border-top: 1px solid var(--border-ink);
  font-size: 12px;
  color: var(--ink-light);
}

.nwc-total-words {
  color: var(--gold-accent);
  font-weight: 700;
  font-size: 14px;
}

.slide-enter-active,
.slide-leave-active {
  transition: all 0.3s ease;
  max-height: 500px;
  overflow: hidden;
}

.slide-enter-from,
.slide-leave-to {
  max-height: 0;
  opacity: 0;
  padding-top: 0;
  margin-top: 0;
}

.stat-ornament {
  position: absolute;
  top: 6px;
  right: 8px;
  color: var(--gold-dark);
  font-size: 8px;
  opacity: 0.3;
}

.stat-icon {
  font-size: 28px;
  margin-bottom: 8px;
}

.stat-value {
  font-size: 28px;
  font-weight: 900;
  margin-bottom: 4px;
}

.stat-label {
  font-size: 12px;
  color: var(--ink-light);
  letter-spacing: 2px;
}

@media (max-width: 768px) {
  .stats-row {
    grid-template-columns: repeat(2, 1fr);
  }
}
</style>
