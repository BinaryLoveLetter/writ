<template>
  <div class="quick-actions">
    <button class="action-card" @click="$emit('navigate', '/novels')">
      <div class="action-icon-wrap">
        <span class="action-icon">📚</span>
      </div>
      <span class="action-label">创建书卷</span>
      <span class="action-desc">开卷有益</span>
    </button>
    <button class="action-card accent" @click="$emit('open-quick-generate')">
      <div class="action-icon-wrap">
        <span class="action-icon">🚀</span>
      </div>
      <span class="action-label">一键成书</span>
      <span class="action-desc">落笔生花</span>
    </button>
    <button class="action-card" @click="$emit('navigate', '/batches')">
      <div class="action-icon-wrap">
        <span class="action-icon">📦</span>
      </div>
      <span class="action-label">批量生成</span>
      <span class="action-desc">多卷齐发</span>
    </button>
    <button class="action-card" @click="$emit('navigate', '/references')">
      <div class="action-icon-wrap">
        <span class="action-icon">📖</span>
      </div>
      <span class="action-label">典籍库</span>
      <span class="action-desc">博古通今</span>
    </button>
    <button class="action-card" @click="$emit('navigate', '/custom-api')">
      <div class="action-icon-wrap">
        <span class="action-icon">⚙️</span>
      </div>
      <span class="action-label">机关术</span>
      <span class="action-desc">巧夺天工</span>
    </button>
    <button
      class="action-card"
      aria-label="导入示例"
      @click="$emit('preview-example')"
    >
      <div class="action-icon-wrap">
        <span class="action-icon">📦</span>
      </div>
      <span class="action-label">示例数据</span>
      <span class="action-desc">快速体验</span>
    </button>
  </div>
</template>

<script setup>
defineEmits(["navigate", "open-quick-generate", "preview-example"]);
</script>

<style scoped>
.quick-actions {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: 16px;
  margin-bottom: 24px;
}

.action-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  padding: 24px 12px 18px;
  background: linear-gradient(160deg, var(--bg-secondary), var(--bg-tertiary));
  border: 1px solid var(--border-gold);
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.4s cubic-bezier(0.25, 0.46, 0.45, 0.94);
  color: var(--paper-white);
  position: relative;
  overflow: hidden;
}

.action-card::before {
  content: "";
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 2px;
  background: linear-gradient(
    90deg,
    transparent,
    var(--gold-dark),
    var(--gold-accent),
    var(--gold-dark),
    transparent
  );
  opacity: 0.4;
}

.action-card::after {
  content: "";
  position: absolute;
  top: -50%;
  left: -50%;
  width: 200%;
  height: 200%;
  background: radial-gradient(
    circle,
    rgba(212, 168, 67, 0.06) 0%,
    transparent 60%
  );
  opacity: 0;
  transition: opacity 0.4s;
}

.action-card:hover {
  border-color: var(--gold-accent);
  transform: translateY(-4px);
  box-shadow:
    0 8px 32px rgba(0, 0, 0, 0.4),
    0 0 2px var(--gold-accent),
    0 0 20px rgba(212, 168, 67, 0.1);
}

.action-card:hover::after {
  opacity: 1;
}

.action-card.accent {
  border-color: var(--cinnabar-dark);
  background: linear-gradient(
    160deg,
    rgba(194, 58, 43, 0.08),
    var(--bg-tertiary)
  );
}

.action-card.accent::before {
  background: linear-gradient(
    90deg,
    transparent,
    var(--cinnabar-dark),
    var(--cinnabar),
    var(--cinnabar-dark),
    transparent
  );
  opacity: 0.6;
}

.action-card.accent:hover {
  border-color: var(--cinnabar);
  box-shadow:
    0 8px 32px rgba(0, 0, 0, 0.4),
    0 0 2px var(--cinnabar),
    0 0 20px rgba(194, 58, 43, 0.15);
}

.action-icon-wrap {
  width: 48px;
  height: 48px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  background: rgba(212, 168, 67, 0.08);
  border: 1px solid var(--border-gold);
  position: relative;
  z-index: 1;
}

.action-card.accent .action-icon-wrap {
  background: rgba(194, 58, 43, 0.1);
  border-color: var(--cinnabar-dark);
}

.action-icon {
  font-size: 24px;
}

.action-label {
  font-size: 15px;
  font-weight: 700;
  letter-spacing: 2px;
  position: relative;
  z-index: 1;
  color: var(--gold-light);
}

.action-card.accent .action-label {
  color: var(--cinnabar-light);
}

.action-desc {
  font-size: 11px;
  color: var(--ink-light);
  letter-spacing: 2px;
  position: relative;
  z-index: 1;
}

@media (max-width: 768px) {
  .quick-actions {
    grid-template-columns: repeat(2, 1fr);
  }
}
</style>
