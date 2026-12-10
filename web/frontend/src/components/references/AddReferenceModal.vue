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
      aria-label="添加参考作品"
    >
      <h3 class="cinnabar-text modal-title">添加参考作品</h3>

      <div class="form-group">
        <label>标题 *</label>
        <input
          :value="reference.title"
          class="input-gothic"
          placeholder="作品标题"
          @input="$emit('update-field', 'title', $event.target.value)"
        />
      </div>
      <div class="form-group">
        <label>作者</label>
        <input
          :value="reference.author"
          class="input-gothic"
          placeholder="作者名"
          @input="$emit('update-field', 'author', $event.target.value)"
        />
      </div>
      <div class="form-group">
        <label>剧情类型</label>
        <input
          :value="reference.plot_types"
          class="input-gothic"
          placeholder="例如：都市,言情,复仇"
          @input="$emit('update-field', 'plot_types', $event.target.value)"
        />
      </div>
      <div class="form-group">
        <label>标签</label>
        <input
          :value="reference.tags"
          class="input-gothic"
          placeholder="例如：甜宠,虐恋,爽文"
          @input="$emit('update-field', 'tags', $event.target.value)"
        />
      </div>
      <div class="form-group">
        <label>简介</label>
        <textarea
          :value="reference.summary"
          class="input-gothic"
          rows="3"
          placeholder="作品简介..."
          @input="$emit('update-field', 'summary', $event.target.value)"
        ></textarea>
      </div>

      <div class="modal-actions">
        <button class="btn-gothic" @click="$emit('add-reference')">添加</button>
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
  reference: {
    type: Object,
    required: true,
  },
});

defineEmits(["close", "add-reference", "update-field"]);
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
  margin-bottom: 20px;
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

textarea.input-gothic {
  resize: vertical;
  min-height: 60px;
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
