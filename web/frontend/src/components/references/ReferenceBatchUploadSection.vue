<template>
  <div class="import-section">
    <p class="import-hint">
      选择一个或多个 .txt
      文件，系统会自动从文件名和内容提取标题和摘要。支持批量选择。
    </p>
    <div
      class="upload-area"
      @click="batchFileInput?.click()"
      @dragover.prevent
      @drop.prevent="$emit('batch-drop', $event)"
    >
      <input
        ref="batchFileInput"
        type="file"
        multiple
        accept=".txt,.epub,.pdf,.mobi,.azw3,.html,.htm"
        class="hidden-file-input"
        @change="$emit('batch-upload', $event)"
      />
      <p class="upload-icon">📁</p>
      <p>点击选择文件 或 拖拽文件到此处</p>
      <p class="upload-hint">支持 txt/epub/pdf/mobi/azw3/html，可多选</p>
    </div>
    <div v-if="uploadResults.length > 0" class="upload-results">
      <h4>导入结果：</h4>
      <div
        v-for="(result, index) in uploadResults"
        :key="index"
        :class="['result-item', result.success ? 'success' : 'fail']"
      >
        <span>
          {{ result.success ? "✅" : "❌" }}
          {{ result.filename || result.title }}
        </span>
        <span class="result-msg">{{ result.message }}</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from "vue";

defineProps({
  uploadResults: { type: Array, default: () => [] },
});

defineEmits(["batch-upload", "batch-drop"]);

const batchFileInput = ref(null);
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

.upload-area {
  border: 2px dashed var(--border-gold);
  border-radius: 8px;
  padding: 40px;
  text-align: center;
  cursor: pointer;
  transition: all 0.3s;
}

.upload-area:hover {
  border-color: var(--cinnabar);
  background: rgba(194, 58, 43, 0.05);
}

.upload-icon {
  font-size: 48px;
  margin-bottom: 10px;
}

.upload-hint {
  color: var(--ink-medium);
  font-size: 12px;
  margin-top: 8px;
}

.upload-results {
  margin-top: 20px;
  padding: 15px;
  background: rgba(0, 0, 0, 0.2);
  border-radius: 6px;
  max-height: 300px;
  overflow-y: auto;
}

.upload-results h4 {
  color: var(--gold-accent);
  margin-bottom: 10px;
}

.result-item {
  display: flex;
  justify-content: space-between;
  padding: 8px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.05);
  font-size: 13px;
}

.result-item.success {
  color: var(--jade-light);
}

.result-item.fail {
  color: var(--cinnabar-light);
}

.result-msg {
  color: var(--ink-light);
  font-size: 12px;
}

.hidden-file-input {
  display: none;
}
</style>
