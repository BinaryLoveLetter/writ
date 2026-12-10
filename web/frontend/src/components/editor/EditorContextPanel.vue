<template>
  <div class="ai-context-preview">
    <div v-if="loading" class="ref-loading">⏳ 加载上下文预览...</div>
    <div v-else-if="contextPreview" class="context-content">
      <div
        v-for="(section, key) in contextPreview"
        :key="key"
        class="context-section"
      >
        <div class="context-header" @click="$emit('toggle-section', key)">
          <span>{{ contextLabels[key] || key }}</span>
          <span class="toggle-icon">
            {{ expandedSections[key] ? "▼" : "▶" }}
          </span>
        </div>
        <div v-if="expandedSections[key]" class="context-body">
          <pre>{{ section }}</pre>
        </div>
      </div>
    </div>
    <div v-else class="ref-empty">点击"上下文"标签加载预览</div>
  </div>
</template>

<script setup>
defineProps({
  loading: { type: Boolean, default: false },
  contextPreview: { type: Object, default: null },
  contextLabels: { type: Object, required: true },
  expandedSections: { type: Object, required: true },
});

defineEmits(["toggle-section"]);
</script>

<style scoped>
.ai-context-preview {
  max-height: 400px;
  overflow-y: auto;
}

.context-section {
  border: 1px solid var(--border-color, #333);
  border-radius: 4px;
  margin-bottom: 6px;
}

.context-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 10px;
  cursor: pointer;
  font-size: 13px;
  color: var(--text-secondary, #aaa);
}

.context-header:hover {
  background: var(--bg-tertiary, #1a1a1a);
}

.toggle-icon {
  font-size: 10px;
}

.context-body {
  padding: 8px 10px;
  border-top: 1px solid var(--border-color, #333);
}

.context-body pre {
  font-size: 12px;
  color: var(--text-primary, #ddd);
  white-space: pre-wrap;
  word-break: break-all;
  margin: 0;
}

.ref-loading,
.ref-empty {
  text-align: center;
  padding: 12px;
  color: var(--ink-light);
  font-size: 12px;
}
</style>
