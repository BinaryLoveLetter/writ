<template>
  <div class="ai-publish">
    <h4>📦 出版导出</h4>
    <div class="publish-actions">
      <button
        class="btn-gothic btn-small"
        data-testid="export-epub"
        aria-label="导出ePub"
        @click="$emit('export-epub')"
      >
        📖 导出ePub
      </button>
      <button
        class="btn-gothic btn-small"
        data-testid="export-pdf"
        aria-label="导出PDF"
        @click="$emit('export-pdf')"
      >
        📄 导出PDF
      </button>
      <button
        class="btn-gothic btn-small"
        aria-label="封面Prompt"
        @click="$emit('generate-cover-prompt')"
      >
        🎨 封面Prompt
      </button>
      <button
        class="btn-gothic btn-small"
        aria-label="有声书脚本"
        @click="$emit('generate-audiobook-script')"
      >
        🎙️ 有声书脚本
      </button>
    </div>

    <div v-if="publishResult" class="publish-result">
      <div v-if="publishResult.file_path" class="publish-path">
        📁 {{ publishResult.file_path }}
      </div>
      <div v-if="publishResult.cover_prompt" class="cover-prompt">
        <h5>封面Prompt</h5>
        <pre>{{ coverPromptText }}</pre>
      </div>
    </div>

    <div v-if="loading" class="ref-loading">⏳ 处理中...</div>
  </div>
</template>

<script setup>
import { computed } from "vue";

const props = defineProps({
  loading: {
    type: Boolean,
    default: false,
  },
  publishResult: {
    type: Object,
    default: null,
  },
});

defineEmits([
  "export-epub",
  "export-pdf",
  "generate-cover-prompt",
  "generate-audiobook-script",
]);

const coverPromptText = computed(() => {
  const prompt = props.publishResult?.cover_prompt;
  return typeof prompt === "string" ? prompt : JSON.stringify(prompt, null, 2);
});
</script>

<style scoped>
.ai-publish {
  max-height: 400px;
  overflow-y: auto;
}

.publish-actions {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-bottom: 12px;
}

.publish-result {
  padding: 10px;
  background: var(--bg-tertiary, #1a1a1a);
  border-radius: 6px;
  margin-top: 8px;
}

.publish-path {
  font-size: 12px;
  color: #28a745;
  word-break: break-all;
}

.cover-prompt h5 {
  font-size: 13px;
  margin: 8px 0 4px;
}

.cover-prompt pre {
  font-size: 11px;
  color: var(--text-primary, #ddd);
  white-space: pre-wrap;
  word-break: break-all;
}
</style>
