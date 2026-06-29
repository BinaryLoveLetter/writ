<template>
  <div>
    <div v-if="showOutlineInput" class="ai-outline-input">
      <label>大纲指引（可选）</label>
      <textarea
        :value="outlineText"
        class="outline-textarea"
        placeholder="输入本章大纲，AI将按大纲方向生成..."
        rows="3"
        @input="$emit('update:outlineText', $event.target.value)"
      ></textarea>
    </div>

    <div class="reference-selector">
      <div class="ref-selector-header" @click="$emit('toggle-ref-selector')">
        <span>📚 参考风格</span>
        <span class="toggle-icon">{{ showRefSelector ? "▼" : "▶" }}</span>
      </div>
      <div v-if="showRefSelector" class="ref-selector-body">
        <div v-if="refLoading" class="ref-loading">⏳ 加载中...</div>
        <div v-else-if="availableRefs.length === 0" class="ref-empty">
          暂无已分析的参考小说
        </div>
        <div v-else class="ref-list">
          <div
            v-for="reference in availableRefs"
            :key="reference.id"
            class="ref-item"
            :class="{ selected: selectedRefIds.includes(reference.id) }"
            @click="$emit('toggle-ref', reference.id)"
          >
            <span class="ref-check">
              {{ selectedRefIds.includes(reference.id) ? "✅" : "⬜" }}
            </span>
            <span class="ref-title">{{ reference.title }}</span>
            <span class="ref-genre">{{ reference.plot_types }}</span>
          </div>
        </div>
        <div v-if="selectedRefIds.length > 0" class="ref-selected-info">
          已选 {{ selectedRefIds.length }}/3 本参考
        </div>
      </div>
    </div>

    <div v-if="aiResult" class="ai-result">
      <h4>AI输出：</h4>
      <div class="result-content">{{ aiResult }}</div>
      <div class="ai-result-actions">
        <button
          class="btn-gothic btn-small"
          data-testid="append-ai-result"
          aria-label="追加到编辑器"
          @click="$emit('apply-ai-result')"
        >
          ✅ 追加到编辑器
        </button>
        <button
          class="btn-gothic btn-small"
          data-testid="replace-ai-result"
          aria-label="替换编辑器内容"
          @click="$emit('replace-ai-result')"
        >
          🔄 替换编辑器内容
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
defineProps({
  showOutlineInput: { type: Boolean, default: false },
  outlineText: { type: String, default: "" },
  showRefSelector: { type: Boolean, default: false },
  availableRefs: { type: Array, required: true },
  selectedRefIds: { type: Array, required: true },
  refLoading: { type: Boolean, default: false },
  aiResult: { type: String, default: "" },
});

defineEmits([
  "update:outlineText",
  "toggle-ref-selector",
  "toggle-ref",
  "apply-ai-result",
  "replace-ai-result",
]);
</script>

<style scoped>
.ai-result {
  margin-top: 15px;
  padding: 12px;
  background: var(--bg-tertiary);
  border: 1px solid var(--border-gold);
  border-radius: 6px;
}

.ai-result h4 {
  color: var(--gold-accent);
  margin-bottom: 8px;
  font-size: 13px;
}

.result-content {
  color: var(--ink-light);
  font-size: 13px;
  line-height: 1.6;
  max-height: 300px;
  overflow-y: auto;
  white-space: pre-wrap;
}

.ai-outline-input {
  margin-top: 10px;
}

.reference-selector {
  margin-top: 10px;
  border: 1px solid var(--border-ink);
  border-radius: 4px;
  overflow: hidden;
}

.ref-selector-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 10px;
  background: rgba(212, 168, 67, 0.08);
  cursor: pointer;
  font-size: 13px;
  color: var(--gold-light);
  user-select: none;
}

.ref-selector-header:hover {
  background: rgba(212, 168, 67, 0.15);
}

.toggle-icon {
  font-size: 10px;
}

.ref-selector-body {
  padding: 8px;
  max-height: 200px;
  overflow-y: auto;
}

.ref-loading,
.ref-empty {
  text-align: center;
  padding: 12px;
  color: var(--ink-light);
  font-size: 12px;
}

.ref-list {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.ref-item {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 8px;
  border-radius: 4px;
  cursor: pointer;
  font-size: 12px;
  color: var(--ink-light);
  transition: all 0.15s ease;
}

.ref-item:hover {
  background: rgba(255, 255, 255, 0.05);
}

.ref-item.selected {
  background: rgba(212, 168, 67, 0.12);
  color: var(--gold-light);
  border: 1px solid rgba(212, 168, 67, 0.3);
}

.ref-check {
  flex-shrink: 0;
  width: 16px;
}

.ref-title {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.ref-genre {
  flex-shrink: 0;
  font-size: 10px;
  padding: 1px 5px;
  background: rgba(194, 58, 43, 0.15);
  border-radius: 8px;
  border: 1px solid var(--border-gold);
}

.ref-selected-info {
  text-align: center;
  padding: 6px;
  font-size: 11px;
  color: var(--gold-accent);
  border-top: 1px solid var(--border-ink);
  margin-top: 6px;
}

.ai-outline-input label {
  color: var(--ink-light);
  font-size: 12px;
  display: block;
  margin-bottom: 4px;
}

.outline-textarea {
  width: 100%;
  padding: 8px 10px;
  background: var(--bg-secondary);
  border: 1px solid var(--border-ink);
  border-radius: 4px;
  color: var(--paper-white);
  font-family: var(--font-primary);
  font-size: 13px;
  line-height: 1.5;
  resize: vertical;
}

.outline-textarea:focus {
  outline: none;
  border-color: var(--gold-accent);
}

.ai-result-actions {
  display: flex;
  gap: 8px;
  margin-top: 10px;
}
</style>
