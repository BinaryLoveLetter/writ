<template>
  <div class="form-group">
    <label>📖 小说规模</label>
    <div class="scale-grid">
      <button
        v-for="preset in scalePresets"
        :key="preset.value"
        class="scale-card"
        :class="{ active: selectedScale === preset.value }"
        @click="$emit('select-scale', preset.value)"
      >
        <span class="scale-icon">{{ preset.icon }}</span>
        <span class="scale-name">{{ preset.label }}</span>
        <span class="scale-detail">{{ preset.detail }}</span>
      </button>
    </div>
    <div class="param-explain">
      <p>
        💡
        <b>规模选择建议：</b
        >首次使用建议从「20万短故事」开始体验效果。规模越大，生成时间越长，对API稳定性要求越高。100万字以上建议分多次生成。
      </p>
    </div>
  </div>
</template>

<script setup>
defineProps({
  scalePresets: { type: Array, required: true },
  selectedScale: { type: String, required: true },
});

defineEmits(["select-scale"]);
</script>

<style scoped>
.form-group {
  margin-bottom: 20px;
}

.form-group label {
  display: block;
  color: var(--paper-white);
  margin-bottom: 8px;
  font-weight: 600;
  font-size: 14px;
  letter-spacing: 1px;
}

.param-explain {
  margin-top: 10px;
  padding: 12px 14px;
  background: rgba(212, 168, 67, 0.05);
  border-left: 3px solid var(--gold-accent);
  border-radius: 0 6px 6px 0;
}

.param-explain p {
  margin: 6px 0;
  color: var(--paper-white);
  font-size: 13px;
  line-height: 1.7;
}

.param-explain b {
  color: var(--gold-light);
}

.scale-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 10px;
}

.scale-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 14px 8px;
  background: var(--bg-dark);
  border: 2px solid var(--border-gold);
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.3s;
  text-align: center;
  color: var(--paper-white);
}

.scale-card:hover {
  border-color: var(--gold-accent);
  background: rgba(212, 168, 67, 0.06);
  transform: translateY(-2px);
}

.scale-card.active {
  border-color: var(--cinnabar);
  background: rgba(194, 58, 43, 0.12);
  box-shadow: 0 0 12px rgba(194, 58, 43, 0.2);
}

.scale-icon {
  font-size: 28px;
  margin-bottom: 6px;
}

.scale-name {
  color: var(--paper-white);
  font-size: 14px;
  font-weight: 700;
  letter-spacing: 1px;
}

.scale-detail {
  color: var(--ink-light);
  font-size: 11px;
  margin-top: 3px;
}

@media (max-width: 768px) {
  .scale-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}
</style>
