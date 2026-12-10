<template>
  <div class="step-select">
    <div class="create-new-btn" @click="$emit('create-new')">
      <span class="create-icon">✨</span>
      <span class="create-text">创建新书卷并生成</span>
      <span class="create-arrow">→</span>
    </div>

    <div v-if="recentNovels.length > 0" class="select-divider">
      <span class="sd-line"></span>
      <span class="sd-text">或选择已有书卷</span>
      <span class="sd-line"></span>
    </div>

    <div v-if="recentNovels.length > 0" class="novel-select-list">
      <div
        v-for="novel in recentNovels"
        :key="novel.id"
        class="novel-select-item"
        @click="$emit('start-generate', novel.id)"
      >
        <span>📚 {{ novel.title }}</span>
        <span class="novel-genre">{{ novel.genre || "未分类" }}</span>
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
});

defineEmits(["create-new", "start-generate"]);
</script>

<style scoped>
.novel-select-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  max-height: 300px;
  overflow-y: auto;
}

.novel-select-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 14px 18px;
  background: rgba(0, 0, 0, 0.3);
  border: 1px solid var(--border-ink);
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.3s;
  color: var(--paper-white);
}

.novel-select-item:hover {
  border-color: var(--border-gold);
  background: rgba(212, 168, 67, 0.06);
}

.novel-genre {
  color: var(--ink-light);
  font-size: 12px;
}

.create-new-btn {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px 20px;
  background: linear-gradient(
    135deg,
    rgba(194, 58, 43, 0.12),
    rgba(194, 58, 43, 0.04)
  );
  border: 1px solid var(--cinnabar-dark);
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.3s;
  margin-bottom: 16px;
}

.create-new-btn:hover {
  border-color: var(--cinnabar);
  background: linear-gradient(
    135deg,
    rgba(194, 58, 43, 0.2),
    rgba(194, 58, 43, 0.08)
  );
  box-shadow: 0 4px 16px rgba(194, 58, 43, 0.15);
  transform: translateY(-2px);
}

.create-icon {
  font-size: 24px;
}

.create-text {
  flex: 1;
  color: var(--cinnabar-light);
  font-size: 15px;
  font-weight: 600;
  letter-spacing: 2px;
}

.create-arrow {
  color: var(--cinnabar);
  font-size: 18px;
  transition: transform 0.3s;
}

.create-new-btn:hover .create-arrow {
  transform: translateX(4px);
}

.select-divider {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 12px 0;
}

.sd-line {
  flex: 1;
  height: 1px;
  background: var(--border-ink);
}

.sd-text {
  color: var(--ink-medium);
  font-size: 12px;
  letter-spacing: 1px;
  white-space: nowrap;
}
</style>
