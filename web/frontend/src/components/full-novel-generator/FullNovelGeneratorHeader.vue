<template>
  <div class="modal-header">
    <h2 class="cinnabar-text">🚀 一键生成小说</h2>
    <button class="close-btn" aria-label="关闭" @click="$emit('close')">
      ×
    </button>
  </div>
</template>

<script setup>
defineEmits(["close"]);
</script>

<style scoped>
.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
  padding-bottom: 16px;
  border-bottom: 1px solid var(--border-gold);
}

.modal-header h2 {
  margin: 0;
  font-size: 20px;
  letter-spacing: 2px;
}

.close-btn {
  background: none;
  border: none;
  color: var(--ink-light);
  font-size: 32px;
  cursor: pointer;
  line-height: 1;
  transition: color 0.2s;
}

.close-btn:hover {
  color: var(--cinnabar);
}

.cinnabar-text {
  color: var(--cinnabar);
  letter-spacing: 1px;
}
</style>
