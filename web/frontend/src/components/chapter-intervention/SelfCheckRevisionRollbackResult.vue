<template>
  <div
    v-if="rollbackResult"
    class="queue-result revision-rollback"
    data-testid="self-check-revision-rollback-result"
  >
    <strong>回滚结果</strong>
    <span>
      #{{ rollbackResult.chapter_number }} ·
      {{ rollbackResult.rolled_back ? "已回滚" : "未回滚" }} ·
      {{ rollbackResult.self_check_restored ? "已恢复原自检" : "未恢复自检" }}
    </span>
  </div>
</template>

<script setup>
defineProps({
  rollbackResult: { type: Object, default: null },
});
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
