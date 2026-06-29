<template>
  <div class="import-section">
    <p class="import-hint">
      将网文数据以JSON数组格式粘贴到下方，每条包含
      title（必填）、author、plot_types、tags、summary 字段。
    </p>
    <textarea
      :value="jsonImportData"
      class="input-gothic import-textarea"
      rows="10"
      :placeholder="jsonPlaceholder"
      @input="$emit('update:json-import-data', $event.target.value)"
    ></textarea>
    <div class="modal-actions">
      <button
        class="btn-gothic"
        :disabled="!jsonImportData.trim()"
        @click="$emit('batch-import-json')"
      >
        🚀 导入
      </button>
      <button class="btn-gothic cancel-button" @click="$emit('close')">
        取消
      </button>
    </div>
  </div>
</template>

<script setup>
defineProps({
  jsonImportData: { type: String, default: "" },
  jsonPlaceholder: { type: String, required: true },
});

defineEmits(["update:json-import-data", "batch-import-json", "close"]);
</script>

<style scoped>
.import-section {
  min-height: 300px;
}

.import-hint {
  color: var(--ink-light);
  font-size: 13px;
  line-height: 1.6;
  margin-bottom: 15px;
}

.import-textarea {
  font-family: monospace;
  width: 100%;
  resize: vertical;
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
