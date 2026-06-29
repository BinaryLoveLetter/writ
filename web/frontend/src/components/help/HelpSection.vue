<template>
  <div class="help-section gothic-card">
    <div class="section-header" @click="$emit('toggle')">
      <div class="section-title-row">
        <span class="section-icon">{{ section.icon }}</span>
        <h3 class="cinnabar-text">{{ section.title }}</h3>
      </div>
      <span class="toggle-icon" :class="{ expanded }">▾</span>
    </div>
    <div v-if="expanded" class="section-body">
      <p class="section-desc">{{ section.description }}</p>
      <div
        v-for="(feature, index) in section.features"
        :key="index"
        class="feature-item"
      >
        <div class="feature-name gold-badge">{{ feature.name }}</div>
        <p class="feature-desc">{{ feature.desc }}</p>
        <div v-if="feature.tips" class="feature-tips">
          <span class="tip-label">💡 提示：</span>
          <span>{{ feature.tips }}</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
defineProps({
  section: { type: Object, required: true },
  expanded: { type: Boolean, default: false },
});

defineEmits(["toggle"]);
</script>

<style scoped>
.help-section {
  padding: 0;
  cursor: pointer;
}

.help-section:hover {
  transform: none;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 18px 20px;
}

.section-title-row {
  display: flex;
  align-items: center;
  gap: 10px;
}

.section-icon {
  font-size: 22px;
}

.section-header h3 {
  margin: 0;
  font-size: 16px;
  letter-spacing: 2px;
}

.toggle-icon {
  color: var(--ink-light);
  font-size: 16px;
  transition: transform 0.3s;
}

.toggle-icon.expanded {
  transform: rotate(180deg);
}

.section-body {
  padding: 0 20px 20px;
  border-top: 1px solid var(--border-ink);
}

.section-desc {
  color: var(--ink-light);
  font-size: 14px;
  line-height: 1.8;
  margin: 16px 0;
  letter-spacing: 1px;
}

.feature-item {
  margin-bottom: 16px;
  padding: 12px 14px;
  background: rgba(0, 0, 0, 0.2);
  border-radius: 6px;
  border: 1px solid transparent;
  transition: border-color 0.2s;
}

.feature-item:hover {
  border-color: var(--border-gold);
}

.feature-name {
  margin-bottom: 8px;
  font-size: 13px;
}

.feature-desc {
  color: var(--paper-white);
  font-size: 13px;
  line-height: 1.8;
  margin: 0;
  letter-spacing: 0.5px;
}

.feature-tips {
  margin-top: 8px;
  padding: 8px 12px;
  background: rgba(212, 168, 67, 0.06);
  border-left: 2px solid var(--gold-accent);
  border-radius: 0 4px 4px 0;
  font-size: 12px;
  color: var(--gold-light);
  line-height: 1.6;
}

.tip-label {
  font-weight: 600;
}

.cinnabar-text {
  color: var(--cinnabar);
  letter-spacing: 1px;
}

.gold-badge {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 3px 10px;
  background: linear-gradient(
    135deg,
    rgba(212, 168, 67, 0.15),
    rgba(212, 168, 67, 0.05)
  );
  border: 1px solid var(--border-gold);
  border-radius: 3px;
  color: var(--gold-light);
  font-size: 12px;
  letter-spacing: 1px;
}
</style>
