<template>
  <div class="stats-row">
    <div
      class="stat-box gothic-card clickable"
      @click="$emit('scroll-to-section', 'chapters')"
    >
      <div class="stat-icon">📝</div>
      <div class="stat-value">{{ chapterCount }}</div>
      <div class="stat-label">章节数 ↓</div>
    </div>

    <div
      class="stat-box gothic-card clickable"
      @click="$emit('scroll-to-section', 'characters')"
    >
      <div class="stat-icon">👥</div>
      <div class="stat-value">{{ characterCount }}</div>
      <div class="stat-label">角色数 ↓</div>
    </div>

    <div class="stat-box gothic-card">
      <div class="stat-icon">✍️</div>
      <div class="stat-value">{{ totalWords }}</div>
      <div class="stat-label">总字数</div>
    </div>
  </div>
</template>

<script setup>
defineProps({
  chapterCount: { type: Number, default: 0 },
  characterCount: { type: Number, default: 0 },
  totalWords: { type: [Number, String], default: 0 },
});

defineEmits(["scroll-to-section"]);
</script>

<style scoped>
.stats-row {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: 15px;
  margin-bottom: 20px;
}

.stat-box {
  text-align: center;
  padding: 20px;
}

.stat-icon {
  font-size: 32px;
  margin-bottom: 10px;
}

.stat-value {
  font-size: 28px;
  color: var(--cinnabar);
  font-weight: bold;
  margin-bottom: 5px;
}

.stat-label {
  color: var(--ink-light);
  font-size: 13px;
}

.stat-box.clickable {
  cursor: pointer;
  transition: all 0.3s;
}

.stat-box.clickable:hover {
  border-color: var(--cinnabar);
  transform: translateY(-3px);
  box-shadow: var(--shadow-cinnabar);
}
</style>
