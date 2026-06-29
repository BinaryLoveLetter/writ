<template>
  <GothicModal
    :model-value="modelValue"
    title="修订草稿预览"
    size="large"
    @update:model-value="$emit('update:modelValue', $event)"
  >
    <div v-if="preview.loading" class="draft-loading">正在生成修订草稿...</div>
    <div v-else-if="preview.error" class="draft-error">
      {{ preview.error }}
    </div>
    <div
      v-else
      class="draft-preview"
      data-testid="character-issue-draft-preview"
    >
      <div class="draft-info">
        <span>原文字数：{{ preview.original_word_count }}</span>
        <span>草稿字数：{{ preview.draft_word_count }}</span>
        <span class="draft-warning">⚠ 仅在确认后覆盖正文</span>
      </div>
      <div class="draft-diff">
        <div class="diff-header">修订草稿内容（仅修正人物一致性问题）</div>
        <pre
          class="draft-content"
          data-testid="character-issue-draft-content"
          >{{ preview.draft_content }}</pre
        >
      </div>
      <div class="draft-actions">
        <button
          class="btn-gothic btn-confirm"
          data-testid="character-issue-apply"
          :disabled="applying"
          @click="$emit('apply')"
        >
          {{ applying ? "应用修订中..." : "✅ 确认应用修订" }}
        </button>
        <button
          class="btn-gothic btn-cancel"
          @click="$emit('update:modelValue', false)"
        >
          取消
        </button>
      </div>
      <div
        v-if="applyResult"
        class="apply-result"
        :class="applyResult.success ? 'success' : 'error'"
      >
        <p v-if="applyResult.success">
          ✅ 修订已应用！
          <span v-if="applyResult.revision_id">
            <button
              class="btn-link"
              data-testid="character-issue-rollback"
              @click="$emit('rollback', applyResult.revision_id)"
            >
              回滚
            </button>
          </span>
        </p>
        <p v-else>❌ {{ applyResult.error }}</p>
      </div>
    </div>
  </GothicModal>
</template>

<script setup>
import GothicModal from "../GothicModal.vue";

defineProps({
  modelValue: { type: Boolean, default: false },
  preview: { type: Object, required: true },
  applying: { type: Boolean, default: false },
  applyResult: { type: Object, default: null },
});

defineEmits(["update:modelValue", "apply", "rollback"]);
</script>

<style scoped>
.btn-confirm {
  border-color: #4caf50;
  color: #4caf50;
}

.btn-cancel {
  border-color: #888;
  color: #888;
}

.draft-loading,
.draft-error {
  padding: 2rem;
  text-align: center;
  color: #999;
}

.draft-error {
  color: #ff6b6b;
}

.draft-info {
  display: flex;
  gap: 1rem;
  margin-bottom: 1rem;
  font-size: 0.85rem;
  color: #aaa;
}

.draft-warning {
  color: #ff9800;
  font-weight: 600;
}

.draft-diff {
  margin-bottom: 1rem;
}

.diff-header {
  font-size: 0.85rem;
  color: #ce93d8;
  margin-bottom: 0.5rem;
}

.draft-content {
  max-height: 50vh;
  overflow-y: auto;
  padding: 1rem;
  background: rgba(0, 0, 0, 0.2);
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 6px;
  color: #ddd;
  font-size: 0.85rem;
  line-height: 1.6;
  white-space: pre-wrap;
  font-family: inherit;
}

.draft-actions {
  display: flex;
  gap: 0.75rem;
  margin-bottom: 1rem;
}

.apply-result {
  padding: 0.75rem;
  border-radius: 6px;
  font-size: 0.9rem;
}

.apply-result.success {
  background: rgba(76, 175, 80, 0.1);
  color: #4caf50;
}

.apply-result.error {
  background: rgba(255, 107, 107, 0.1);
  color: #ff6b6b;
}

.btn-link {
  background: none;
  border: none;
  color: #ff9800;
  text-decoration: underline;
  cursor: pointer;
  padding: 0;
  font-size: inherit;
}
</style>
