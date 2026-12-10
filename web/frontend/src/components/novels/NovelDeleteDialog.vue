<template>
  <GothicModal
    :model-value="modelValue"
    title="⚠️ 确认删除"
    max-width="400px"
    :closable="false"
    @update:model-value="$emit('update:modelValue', $event)"
  >
    <p class="delete-message">
      确定要删除《{{ novel?.title }}》吗？<br />
      此操作不可恢复！
    </p>
    <template #footer>
      <button
        class="btn-gothic danger-btn"
        aria-label="确认删除"
        @click="$emit('confirm')"
      >
        🗑️ 确认删除
      </button>
      <button
        class="btn-gothic cancel-btn"
        aria-label="取消"
        @click="$emit('cancel')"
      >
        取消
      </button>
    </template>
  </GothicModal>
</template>

<script setup>
import GothicModal from "../GothicModal.vue";

defineProps({
  modelValue: {
    type: Boolean,
    default: false,
  },
  novel: {
    type: Object,
    default: null,
  },
});

defineEmits(["cancel", "confirm", "update:modelValue"]);
</script>

<style scoped>
.delete-message {
  color: var(--ink-light);
  line-height: 1.6;
}

.btn-gothic {
  padding: 10px 20px;
  background: var(--cinnabar-dark);
  border: 1px solid var(--cinnabar);
  color: var(--paper-light);
  border-radius: 4px;
  cursor: pointer;
  font-size: 14px;
  transition: all 0.3s;
}

.btn-gothic:hover:not(:disabled) {
  background: var(--cinnabar);
  box-shadow: 0 5px 15px rgba(194, 58, 43, 0.35);
}

.danger-btn {
  background: var(--cinnabar-dark);
}

.cancel-btn {
  border-color: var(--ink-medium);
}
</style>
