<template>
  <div class="import-section">
    <p class="import-hint">
      输入网文链接（每行一个），支持 HTTP/HTTPS 链接和 thunder://
      迅雷链接。系统将自动抓取内容并导入。
    </p>
    <div class="form-group">
      <label>链接列表 *</label>
      <textarea
        :value="linkUrls"
        class="input-gothic import-textarea"
        rows="6"
        placeholder="https://www.example.com/novel/12345&#10;https://another-site.com/book/abc&#10;thunder://QUFodHRw..."
        @input="$emit('update:link-urls', $event.target.value)"
      ></textarea>
    </div>
    <div class="form-group inline-options">
      <label class="checkbox-label">
        <input
          :checked="linksAutoAnalyze"
          type="checkbox"
          @change="$emit('update:links-auto-analyze', $event.target.checked)"
        />
        自动AI分析
      </label>
    </div>
    <div class="modal-actions">
      <button
        class="btn-gothic"
        :disabled="!linkUrls.trim() || linksImporting"
        @click="$emit('import-links')"
      >
        {{ linksImporting ? "⏳ 导入中..." : "🔗 开始导入" }}
      </button>
    </div>
    <div v-if="linksResult" class="upload-results">
      <h4>导入结果：</h4>
      <div
        class="result-item"
        :class="linksResult.failed > 0 ? 'warning' : 'success'"
      >
        <span>✅ 成功: {{ linksResult.imported }} 部</span>
        <span class="result-msg">失败: {{ linksResult.failed }}</span>
      </div>
      <div
        v-if="linksResult.results && linksResult.results.length"
        class="link-results"
      >
        <div
          v-for="(result, index) in linksResult.results"
          :key="index"
          :class="['result-item', result.success ? 'success' : 'fail']"
        >
          <span>
            {{ result.success ? "✅" : "❌" }}
            {{ result.title || result.url }}
          </span>
          <span class="result-msg">
            {{ result.success ? "导入成功" : result.message || "导入失败" }}
          </span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
defineProps({
  linkUrls: { type: String, default: "" },
  linksAutoAnalyze: { type: Boolean, default: true },
  linksImporting: { type: Boolean, default: false },
  linksResult: { type: Object, default: null },
});

defineEmits(["update:link-urls", "update:links-auto-analyze", "import-links"]);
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
