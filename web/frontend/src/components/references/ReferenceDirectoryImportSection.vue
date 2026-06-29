<template>
  <div class="import-section">
    <p class="import-hint">
      输入本地目录路径，系统将扫描目录中的所有支持格式的文件并批量导入。与「扫描监听文件夹」不同，此处可指定任意目录。
    </p>
    <div class="form-group">
      <label>目录路径 *</label>
      <input
        :value="directoryPath"
        class="input-gothic"
        placeholder="例如：D:\novels\玄幻 或 /home/user/novels"
        @input="$emit('update:directory-path', $event.target.value)"
      />
    </div>
    <div class="form-group inline-options">
      <label class="checkbox-label">
        <input
          :checked="directoryRecursive"
          type="checkbox"
          @change="$emit('update:directory-recursive', $event.target.checked)"
        />
        递归扫描子目录
      </label>
      <label class="checkbox-label">
        <input
          :checked="directoryAutoAnalyze"
          type="checkbox"
          @change="
            $emit('update:directory-auto-analyze', $event.target.checked)
          "
        />
        自动AI分析
      </label>
    </div>
    <div class="form-group">
      <label>最大文件数</label>
      <input
        :value="directoryMaxFiles"
        type="number"
        class="input-gothic max-files-input"
        min="1"
        max="10000"
        @input="
          $emit('update:directory-max-files', Number($event.target.value))
        "
      />
    </div>
    <div class="modal-actions">
      <button
        class="btn-gothic"
        :disabled="!directoryPath.trim() || directoryImporting"
        @click="$emit('import-directory')"
      >
        {{ directoryImporting ? "⏳ 导入中..." : "📂 开始导入" }}
      </button>
    </div>
    <div v-if="directoryResult" class="upload-results">
      <h4>导入结果：</h4>
      <div
        class="result-item"
        :class="directoryResult.failed > 0 ? 'warning' : 'success'"
      >
        <span>✅ 导入: {{ directoryResult.imported }} 部</span>
        <span class="result-msg">
          跳过: {{ directoryResult.skipped }} | 失败:
          {{ directoryResult.failed }}
        </span>
      </div>
      <div
        v-if="directoryResult.errors && directoryResult.errors.length"
        class="directory-errors"
      >
        <div
          v-for="(error, index) in directoryResult.errors.slice(0, 5)"
          :key="index"
          class="result-item fail"
        >
          <span>❌ {{ error }}</span>
        </div>
        <div v-if="directoryResult.errors.length > 5" class="result-msg">
          ...还有 {{ directoryResult.errors.length - 5 }} 个错误
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
defineProps({
  directoryPath: { type: String, default: "" },
  directoryRecursive: { type: Boolean, default: true },
  directoryAutoAnalyze: { type: Boolean, default: true },
  directoryMaxFiles: { type: Number, default: 1000 },
  directoryImporting: { type: Boolean, default: false },
  directoryResult: { type: Object, default: null },
});

defineEmits([
  "update:directory-path",
  "update:directory-recursive",
  "update:directory-auto-analyze",
  "update:directory-max-files",
  "import-directory",
]);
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

.inline-options {
  display: flex;
  gap: 16px;
  align-items: center;
}

.checkbox-label {
  display: flex !important;
  align-items: center;
  gap: 6px;
  margin: 0 !important;
}

.max-files-input {
  width: 120px;
}

.modal-actions {
  display: flex;
  gap: 10px;
  justify-content: flex-end;
  margin-top: 30px;
  padding-top: 20px;
  border-top: 1px solid var(--border-ink);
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

.result-item.warning {
  color: var(--gold-accent);
}

.result-msg {
  color: var(--ink-light);
  font-size: 12px;
}
</style>
