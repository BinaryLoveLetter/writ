<template>
  <div class="director-mode-section">
    <h4>🎬 导演模式</h4>
    <div class="director-input-row">
      <input
        :value="input"
        class="director-input"
        placeholder="输入方向，AI写细节..."
        @input="$emit('update:input', $event.target.value)"
        @keyup.enter="$emit('expand')"
      />
      <select
        :value="type"
        class="director-type-select"
        @change="$emit('update:type', $event.target.value)"
      >
        <option value="">自动识别</option>
        <option value="action">⚔️ 动作→场景</option>
        <option value="dialogue">💬 对话→交互</option>
        <option value="narration">🌅 叙述→氛围</option>
        <option value="description">🖼️ 描写→画面</option>
      </select>
      <button
        class="btn-gothic btn-small"
        :disabled="!input.trim() || aiLoading"
        aria-label="导演模式扩展"
        @click="$emit('expand')"
      >
        🎬 扩展
      </button>
    </div>
    <div v-if="result" class="director-result">
      <div class="director-result-header">
        <span class="director-type-badge">{{ result.input_type_label }}</span>
        <button
          class="btn-gothic btn-tiny"
          aria-label="插入"
          @click="$emit('insert-result')"
        >
          📥 插入编辑器
        </button>
      </div>
      <div class="director-result-text">
        {{ result.expanded_text }}
      </div>
    </div>
  </div>
</template>

<script setup>
defineProps({
  input: {
    type: String,
    default: "",
  },
  type: {
    type: String,
    default: "",
  },
  result: {
    type: Object,
    default: null,
  },
  aiLoading: {
    type: Boolean,
    default: false,
  },
});

defineEmits(["update:input", "update:type", "expand", "insert-result"]);
</script>

<style scoped>
.director-mode-section {
  margin-top: 12px;
  padding-top: 10px;
  border-top: 1px solid var(--border-color, #333);
}

.director-mode-section h4 {
  font-size: 13px;
  margin-bottom: 8px;
  color: #d4a017;
}

.director-input-row {
  display: flex;
  gap: 6px;
  align-items: center;
}

.director-input {
  flex: 1;
  padding: 6px 10px;
  background: var(--bg-tertiary, #1a1a1a);
  border: 1px solid var(--border-color, #333);
  border-radius: 4px;
  color: var(--text-primary, #ddd);
  font-size: 13px;
}

.director-input:focus {
  border-color: #d4a017;
  outline: none;
}

.director-type-select {
  padding: 6px 8px;
  background: var(--bg-tertiary, #1a1a1a);
  border: 1px solid var(--border-color, #333);
  border-radius: 4px;
  color: var(--text-primary, #ddd);
  font-size: 12px;
}

.director-result {
  margin-top: 8px;
  padding: 8px;
  background: var(--bg-tertiary, #1a1a1a);
  border: 1px solid var(--border-color, #333);
  border-radius: 6px;
}

.director-result-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 6px;
}

.director-type-badge {
  font-size: 11px;
  padding: 2px 8px;
  background: rgba(212, 160, 23, 0.15);
  color: #d4a017;
  border-radius: 3px;
}

.btn-tiny {
  font-size: 10px;
  padding: 2px 8px;
}

.director-result-text {
  font-size: 13px;
  color: var(--text-primary, #ddd);
  line-height: 1.7;
  white-space: pre-wrap;
}
</style>
