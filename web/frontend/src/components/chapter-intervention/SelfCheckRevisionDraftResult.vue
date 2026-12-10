<template>
  <div
    v-if="revisionDraft"
    class="queue-result revision-draft"
    data-testid="self-check-revision-draft-result"
  >
    <strong>修订草稿</strong>
    <span>
      #{{ revisionDraft.chapter_number }} ·
      {{ revisionDraft.draft_word_count || 0 }} 字 ·
      {{ revisionDraft.saved ? "已保存" : "未保存" }}
    </span>
    <p>{{ revisionDraftPreview }}</p>
    <button
      v-if="canApplyRevisionDraft"
      type="button"
      class="btn-gothic btn-small btn-primary"
      data-testid="self-check-revision-apply"
      :disabled="applyLoading"
      @click="$emit('apply-draft')"
    >
      {{ applyLoading ? "应用中..." : "应用草稿并复检" }}
    </button>
  </div>
</template>

<script setup>
defineProps({
  revisionDraft: { type: Object, default: null },
  revisionDraftPreview: { type: String, default: "" },
  canApplyRevisionDraft: { type: Boolean, default: false },
  applyLoading: { type: Boolean, default: false },
});

defineEmits(["apply-draft"]);
</script>

<style scoped>
.queue-result {
  display: grid;
  gap: 5px;
  padding: 8px 10px;
  border: 1px solid rgba(76, 175, 80, 0.45);
  border-radius: 6px;
  color: var(--paper-white);
  background: rgba(76, 175, 80, 0.12);
  font-size: 12px;
}

.queue-result span {
  color: var(--ink-light);
}
</style>
