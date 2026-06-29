<template>
  <div v-if="canGenerate" class="form-group">
    <label>🎯 创意变体</label>
    <button
      class="btn-gothic btn-variant-gen"
      :disabled="variantLoading"
      aria-label="生成变体方案"
      @click="$emit('generate')"
    >
      {{ variantLoading ? "⏳ 生成中..." : "🎲 生成3个创意变体" }}
    </button>
    <div v-if="variants.length > 0" class="variant-cards">
      <div
        v-for="variant in variants"
        :key="variant.variant_id"
        class="variant-card"
        :class="{ selected: isSelected(variant) }"
        @click="$emit('select', variant)"
      >
        <div class="variant-header">
          <span class="variant-name">{{ variant.variant_name }}</span>
          <span class="variant-tone">{{ variant.tone }}</span>
        </div>
        <div class="variant-body">
          <p class="variant-concept">{{ variant.core_concept }}</p>
          <p class="variant-conflict">⚡ {{ variant.main_conflict }}</p>
          <p class="variant-protagonist">👤 {{ variant.protagonist_type }}</p>
          <p class="variant-arc">📖 {{ variant.story_arc }}</p>
          <p class="variant-hook">🪝 {{ variant.hook }}</p>
          <p class="variant-unique">✨ {{ variant.unique_element }}</p>
        </div>
        <div v-if="isSelected(variant)" class="variant-check">✅ 已选择</div>
      </div>
    </div>
    <p v-if="variants.length > 0 && !selectedVariant" class="variant-hint">
      👆 点击选择一个创意方向（可选，不选则自动匹配）
    </p>
  </div>
</template>

<script setup>
const props = defineProps({
  canGenerate: {
    type: Boolean,
    default: false,
  },
  selectedVariant: {
    type: Object,
    default: null,
  },
  variantLoading: {
    type: Boolean,
    default: false,
  },
  variants: {
    type: Array,
    default: () => [],
  },
});

defineEmits(["generate", "select"]);

function isSelected(variant) {
  return (
    props.selectedVariant &&
    props.selectedVariant.variant_id === variant.variant_id
  );
}
</script>

<style scoped>
.form-group {
  margin-bottom: 20px;
}

.form-group label {
  display: block;
  color: var(--ink-light);
  margin-bottom: 8px;
  font-size: 14px;
  font-weight: 500;
  letter-spacing: 1px;
}

.btn-gothic {
  padding: 10px 20px;
  background: var(--cinnabar-dark);
  border: 1px solid var(--cinnabar);
  color: var(--paper-light);
  border-radius: 4px;
  cursor: pointer;
  font-size: 14px;
  transition: all 0.3s;
}

.btn-gothic:hover:not(:disabled) {
  background: var(--cinnabar);
  box-shadow: 0 5px 15px rgba(194, 58, 43, 0.35);
}

.btn-gothic:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.btn-variant-gen {
  width: 100%;
  margin-bottom: 12px;
  background: linear-gradient(
    135deg,
    rgba(220, 38, 38, 0.1),
    rgba(220, 38, 38, 0.05)
  );
}

.variant-cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 12px;
}

.variant-card {
  background: rgba(0, 0, 0, 0.3);
  border: 1px solid var(--ink-medium, #444);
  border-radius: 8px;
  padding: 14px;
  cursor: pointer;
  transition: all 0.2s ease;
  position: relative;
}

.variant-card:hover {
  border-color: var(--cinnabar, #dc2626);
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(220, 38, 38, 0.15);
}

.variant-card.selected {
  border-color: var(--cinnabar, #dc2626);
  background: rgba(220, 38, 38, 0.08);
  box-shadow: 0 0 0 1px var(--cinnabar, #dc2626);
}

.variant-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
}

.variant-name {
  font-weight: 700;
  font-size: 15px;
  color: var(--cinnabar, #dc2626);
}

.variant-tone {
  font-size: 12px;
  padding: 2px 8px;
  border-radius: 10px;
  background: rgba(220, 38, 38, 0.15);
  color: var(--cinnabar, #dc2626);
}

.variant-body p {
  margin: 4px 0;
  font-size: 13px;
  line-height: 1.5;
  color: var(--ink-light, #ccc);
}

.variant-concept {
  font-weight: 600;
  color: var(--ink-lighter, #eee) !important;
}

.variant-check {
  text-align: center;
  margin-top: 8px;
  font-weight: 700;
  color: var(--cinnabar, #dc2626);
}

.variant-hint {
  text-align: center;
  font-size: 13px;
  color: var(--ink-medium, #888);
  margin-top: 8px;
}
</style>
