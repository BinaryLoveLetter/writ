<template>
  <div
    v-if="revisionApplyResult"
    class="queue-result revision-apply"
    data-testid="self-check-revision-apply-result"
  >
    <strong>修订结果</strong>
    <span>
      #{{ revisionApplyResult.chapter_number }} ·
      {{ revisionApplyResult.word_count_before || 0 }} →
      {{ revisionApplyResult.word_count_after || 0 }} 字 ·
      {{ revisionApplyStatusText }}
    </span>
    <span v-if="revisionApplyResult.self_check?.overall_rating">
      复检
      {{ revisionApplyResult.self_check.overall_rating }} ·
      {{ revisionApplyResult.self_check.overall_score ?? "-" }} /
      {{ revisionApplyResult.min_required_score ?? "-" }}
    </span>
    <button
      v-if="canRollbackRevision"
      type="button"
      class="btn-gothic btn-small"
      data-testid="self-check-revision-rollback"
      :disabled="rollbackLoading"
      @click="$emit('rollback-revision')"
    >
      {{ rollbackLoading ? "回滚中..." : "回滚本次修订" }}
    </button>
  </div>
</template>

<script setup>
defineProps({
  revisionApplyResult: { type: Object, default: null },
  revisionApplyStatusText: { type: String, default: "" },
  canRollbackRevision: { type: Boolean, default: false },
  rollbackLoading: { type: Boolean, default: false },
});

defineEmits(["rollback-revision"]);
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
