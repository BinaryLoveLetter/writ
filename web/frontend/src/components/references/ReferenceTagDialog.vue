<template>
  <div
    v-if="show"
    class="modal-overlay"
    @click.self="$emit('close')"
    @keydown.escape="$emit('close')"
  >
    <div
      class="modal-content gothic-card"
      role="dialog"
      aria-modal="true"
      aria-label="编辑标签"
    >
      <h3 class="cinnabar-text modal-title">
        🏷️ 编辑标签 — {{ referenceTitle }}
      </h3>
      <div class="form-group">
        <label>{{ field === "plot_types" ? "题材类型" : "自定义标签" }}</label>
        <input
          :value="value"
          class="input-gothic"
          :placeholder="
            field === 'plot_types' ? '例如：玄幻,修仙' : '例如：爽文,甜宠'
          "
          @input="$emit('update:value', $event.target.value)"
        />
      </div>
      <div class="modal-actions">
        <button class="btn-gothic" @click="$emit('save')">保存</button>
        <button class="btn-gothic cancel-button" @click="$emit('close')">
          取消
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
defineProps({
  show: {
    type: Boolean,
    default: false,
  },
  referenceTitle: {
    type: String,
    default: "",
  },
  field: {
    type: String,
    default: "tags",
  },
  value: {
    type: String,
    default: "",
  },
});

defineEmits(["close", "save", "update:value"]);
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.85);
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 1000;
  backdrop-filter: blur(5px);
}

.modal-content {
  max-width: 700px;
  width: 90%;
  max-height: 90vh;
  overflow-y: auto;
}

.modal-title {
  margin-bottom: 16px;
}

.form-group {
  margin-bottom: 20px;
}

.form-group label {
  display: block;
  color: var(--ink-light);
  margin-bottom: 8px;
  font-size: 14px;
  letter-spacing: 1px;
}

.modal-actions {
  display: flex;
  gap: 10px;
  justify-content: flex-end;
  margin-top: 30px;
  padding-top: 20px;
  border-top: 1px solid var(--border-ink);
}

.cancel-button {
  border-color: var(--ink-medium);
}
</style>
