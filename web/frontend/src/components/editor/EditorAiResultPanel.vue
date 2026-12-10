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
      <button
        type="button"
        class="ref-selector-header"
        :aria-expanded="showRefSelector"
        aria-controls="editor-reference-settings"
        @click="$emit('toggle-ref-selector')"
      >
        <span
          >📚 参考风格 ·
          {{
            { auto: "自动参考", manual: "手动参考", off: "不使用参考" }[
              referenceMode
            ]
          }}</span
        >
        <span class="toggle-icon">{{ showRefSelector ? "▼" : "▶" }}</span>
      </button>
      <div
        v-if="showRefSelector"
        id="editor-reference-settings"
        class="ref-selector-body"
      >
        <ReferenceSettingsField
          id-prefix="editor-reference"
          :reference-mode="referenceMode"
          :selected-ref-ids="selectedRefIds"
          :available-refs="availableRefs"
          :loading="refLoading"
          :load-error="refLoadError"
          :disabled="referenceSaving"
          @update:reference-mode="$emit('update:reference-mode', $event)"
          @toggle-ref="$emit('toggle-ref', $event)"
          @reload="$emit('reload-references')"
        />
        <button
          type="button"
          class="btn-gothic btn-small"
          data-testid="save-reference-settings"
          :disabled="!referenceDirty || referenceSaving"
          :aria-describedby="
            referenceSaveError ? 'editor-reference-save-error' : undefined
          "
          @click="$emit('save-reference-settings')"
        >
          {{ referenceSaving ? "正在保存参考设置…" : "保存参考设置" }}
        </button>
        <p class="reference-save-status" role="status">
          {{
            referenceDirty
              ? "当前更改尚未保存；开始生成前会先保存。"
              : "当前参考设置已保存。"
          }}
        </p>
      </div>
      <p
        v-if="referenceSaveError"
        id="editor-reference-save-error"
        class="reference-save-error"
        role="alert"
      >
        {{ referenceSaveError }}
      </p>
    </div>

    <div v-if="aiResult" class="ai-result">
      <h4>AI候选稿：</h4>
      <p v-if="aiResultSource" class="candidate-status">{{ aiResultSource }}</p>
      <p
        id="editor-ai-candidate-status"
        class="candidate-status"
        data-testid="ai-candidate-status"
        role="status"
      >
        {{
          aiApplying
            ? "正在保存候选稿，完成前原文保持不变。"
            : aiResultStale
              ? "章节或正文已变化，此候选稿已过期且未保存，请重新生成。"
              : "候选稿未保存到正文，请核对后追加或替换并保存。"
        }}
      </p>
      <div class="result-content">{{ aiResult }}</div>
      <div class="ai-result-actions">
        <button
          type="button"
          class="btn-gothic btn-small"
          data-testid="append-ai-result"
          aria-label="追加并保存"
          aria-describedby="editor-ai-candidate-status"
          :disabled="aiResultStale || aiApplying || aiLoading"
          @click="$emit('apply-ai-result')"
        >
          ✅ 追加并保存
        </button>
        <button
          type="button"
          class="btn-gothic btn-small"
          data-testid="replace-ai-result"
          aria-label="替换并保存"
          aria-describedby="editor-ai-candidate-status"
          :disabled="aiResultStale || aiApplying || aiLoading"
          @click="$emit('replace-ai-result')"
        >
          🔄 替换并保存
        </button>
      </div>
    </div>
    <p
      v-if="saveError"
      class="candidate-save-error"
      data-testid="ai-candidate-save-error"
      role="alert"
    >
      {{ saveError }}
    </p>
    <p v-else-if="saveMessage" class="candidate-status" role="status">
      {{ saveMessage }}
    </p>
    <p
      v-if="saveWarning"
      class="candidate-status"
      data-testid="ai-save-warning"
      role="status"
    >
      {{ saveWarning }}
    </p>
  </div>
</template>

<script setup>
import ReferenceSettingsField from "../ReferenceSettingsField.vue";

defineProps({
  showOutlineInput: { type: Boolean, default: false },
  outlineText: { type: String, default: "" },
  showRefSelector: { type: Boolean, default: false },
  availableRefs: { type: Array, required: true },
  selectedRefIds: { type: Array, required: true },
  referenceMode: { type: String, default: "auto" },
  referenceDirty: { type: Boolean, default: false },
  referenceSaving: { type: Boolean, default: false },
  referenceSaveError: { type: String, default: "" },
  refLoading: { type: Boolean, default: false },
  refLoadError: { type: String, default: "" },
  aiResult: { type: String, default: "" },
  aiResultSource: { type: String, default: "" },
  aiResultStale: { type: Boolean, default: false },
  aiApplying: { type: Boolean, default: false },
  aiLoading: { type: Boolean, default: false },
  saveError: { type: String, default: "" },
  saveMessage: { type: String, default: "" },
  saveWarning: { type: String, default: "" },
});

defineEmits([
  "update:outlineText",
  "toggle-ref-selector",
  "toggle-ref",
  "update:reference-mode",
  "save-reference-settings",
  "reload-references",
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
  color: var(--paper-white);
  font-size: 13px;
  line-height: 1.6;
  max-height: 300px;
  overflow-y: auto;
  white-space: pre-wrap;
}

.candidate-status,
.candidate-save-error {
  margin: 8px 0;
  font-size: 12px;
  line-height: 1.6;
  overflow-wrap: anywhere;
  color: var(--paper-white);
}

.candidate-save-error {
  color: var(--paper-white);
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
  width: 100%;
  border: 0;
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

.ref-selector-header:focus-visible {
  outline: 2px solid var(--gold-accent);
  outline-offset: -2px;
}

.reference-save-status,
.reference-save-error {
  margin: 8px 0 0;
  font-size: 12px;
  line-height: 1.6;
  color: var(--ink-light);
}

.reference-save-error {
  padding: 8px;
  color: var(--paper-white);
}

.toggle-icon {
  font-size: 10px;
}

.ref-selector-body {
  padding: 8px;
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
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 10px;
}
</style>
