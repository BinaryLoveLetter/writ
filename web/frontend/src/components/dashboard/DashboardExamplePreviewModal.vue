<template>
  <div class="modal-overlay" @click.self="$emit('close')">
    <div class="modal-content gothic-card" role="dialog">
      <h3 class="cinnabar-text modal-title">📦 示例数据预览</h3>
      <div v-if="examplePreview?.novels" class="example-list">
        <div
          v-for="novel in examplePreview.novels"
          :key="novel.title"
          class="example-card gothic-card"
        >
          <div class="example-title">{{ novel.title }}</div>
          <div class="example-meta">
            题材: {{ novel.genre }} | 目标: {{ novel.target_chapters }}章
          </div>
          <div class="example-description">
            {{ novel.description }}
          </div>
        </div>
      </div>
      <div class="modal-actions">
        <button class="btn-gothic" @click="$emit('confirm-import')">
          确认导入
        </button>
        <button class="btn-gothic cancel-btn" @click="$emit('close')">
          取消
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
defineProps({
  examplePreview: {
    type: Object,
    default: null,
  },
});

defineEmits(["close", "confirm-import"]);
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.88);
  backdrop-filter: blur(8px);
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 1000;
}

.modal-content {
  max-width: 600px;
  width: 90%;
  padding: 28px;
}

.modal-title {
  margin-bottom: 16px;
}

.example-list {
  max-height: 400px;
  overflow-y: auto;
}

.example-card {
  padding: 12px;
  margin-bottom: 8px;
}

.example-title {
  font-weight: bold;
  color: var(--gold-accent);
}

.example-meta {
  font-size: 12px;
  color: var(--ink-light);
  margin-top: 4px;
}

.example-description {
  font-size: 12px;
  color: var(--ink-light);
  margin-top: 2px;
}

.modal-actions {
  display: flex;
  gap: 12px;
  justify-content: flex-end;
  margin-top: 16px;
}

.cancel-btn {
  border-color: var(--ink-medium);
}
</style>
