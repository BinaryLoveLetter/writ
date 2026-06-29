<template>
  <div class="modal-footer">
    <button
      v-if="!showProgressPanel"
      class="btn-gothic"
      aria-label="取消"
      @click="$emit('close')"
    >
      取消
    </button>
    <button
      v-if="!showProgressPanel"
      class="btn-gothic btn-primary"
      data-testid="start-full-generation"
      :disabled="isGenerating || !isValid"
      aria-label="开始生成"
      @click="$emit('start-generation')"
    >
      🚀 开始生成
    </button>
    <button
      v-if="showProgressPanel && !isGenerating"
      class="btn-gothic"
      aria-label="关闭生成结果"
      @click="$emit('close')"
    >
      关闭
    </button>
  </div>
</template>

<script setup>
defineProps({
  isGenerating: { type: Boolean, default: false },
  isValid: { type: Boolean, default: false },
  showProgressPanel: { type: Boolean, default: false },
});

defineEmits(["close", "start-generation"]);
</script>

<style scoped>
.modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  margin-top: 24px;
  padding-top: 16px;
  border-top: 1px solid var(--border-ink);
}

.btn-gothic {
  padding: 10px 24px;
  background: var(--bg-dark);
  border: 1px solid var(--border-gold);
  border-radius: 4px;
  color: var(--paper-white);
  cursor: pointer;
  transition: all 0.3s;
  font-family: var(--font-primary);
  font-size: 14px;
  letter-spacing: 1px;
}

.btn-gothic:hover:not(:disabled) {
  border-color: var(--gold-accent);
  color: var(--gold-light);
  background: rgba(212, 168, 67, 0.08);
  box-shadow: 0 0 10px rgba(212, 168, 67, 0.15);
}

.btn-gothic:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.btn-primary {
  background: linear-gradient(135deg, var(--cinnabar-dark), var(--cinnabar));
  border-color: var(--cinnabar);
  color: white;
}

.btn-primary:hover:not(:disabled) {
  background: var(--cinnabar);
  box-shadow: 0 4px 16px rgba(194, 58, 43, 0.3);
}
</style>
