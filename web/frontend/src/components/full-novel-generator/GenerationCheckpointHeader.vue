<template>
  <div class="checkpoint-header">
    <h3 class="cinnabar-text">可恢复断点</h3>
    <button
      class="btn-gothic btn-small"
      aria-label="刷新断点"
      @click="$emit('refresh')"
    >
      刷新
    </button>
  </div>
</template>

<script setup>
defineEmits(["refresh"]);
</script>

<style scoped>
.checkpoint-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
}

.checkpoint-header h3 {
  margin: 0;
  font-size: 16px;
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

.btn-small {
  padding: 7px 14px;
  font-size: 13px;
}

.btn-gothic:hover:not(:disabled) {
  border-color: var(--gold-accent);
  color: var(--gold-light);
  background: rgba(212, 168, 67, 0.08);
  box-shadow: 0 0 10px rgba(212, 168, 67, 0.15);
}

.cinnabar-text {
  color: var(--cinnabar);
  letter-spacing: 1px;
}
</style>
