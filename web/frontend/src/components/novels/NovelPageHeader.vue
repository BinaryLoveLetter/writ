<template>
  <div class="page-header">
    <h2 class="title-gothic">📚 我的小说</h2>
    <button
      class="btn-gothic"
      data-testid="create-novel-open"
      aria-label="创建新小说"
      @click="$emit('create')"
    >
      ✨ 创建新小说
    </button>
  </div>
</template>

<script setup>
defineEmits(["create"]);
</script>

<style scoped>
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 30px;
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
</style>
