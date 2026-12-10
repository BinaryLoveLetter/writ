<template>
  <div
    v-if="modelValue"
    class="modal-overlay"
    @click.self="$emit('update:modelValue', false)"
    @keydown.escape="$emit('update:modelValue', false)"
  >
    <div
      class="modal-content gothic-card"
      role="dialog"
      aria-modal="true"
      :aria-label="title"
    >
      <h3>{{ title }}</h3>
      <slot></slot>
      <div class="modal-actions">
        <button
          class="btn-gothic"
          :class="{ 'btn-delete': confirmDanger }"
          @click="$emit('confirm')"
        >
          {{ confirmText }}
        </button>
        <button
          class="btn-gothic btn-cancel"
          @click="$emit('update:modelValue', false)"
        >
          取消
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
defineProps({
  confirmDanger: {
    type: Boolean,
    default: false,
  },
  confirmText: {
    type: String,
    required: true,
  },
  modelValue: {
    type: Boolean,
    default: false,
  },
  title: {
    type: String,
    required: true,
  },
});

defineEmits(["confirm", "update:modelValue"]);
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.8);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.modal-content {
  max-width: 500px;
  width: 90%;
  padding: 30px;
}

.modal-content h3 {
  color: var(--cinnabar);
  margin-bottom: 20px;
}

.modal-actions {
  display: flex;
  gap: 10px;
  justify-content: flex-end;
  margin-top: 20px;
}

.btn-cancel {
  background: var(--bg-tertiary);
  border-color: var(--border-shadow);
}

.btn-cancel:hover {
  background: var(--bg-secondary);
}
</style>
