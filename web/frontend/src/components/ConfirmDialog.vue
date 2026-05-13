<template>
  <GothicModal
    v-model="state.visible"
    :title="state.title"
    max-width="420px"
    :closable="false"
  >
    <p class="confirm-message" :class="`confirm-${state.type}`">
      {{ state.message }}
    </p>
    <template #footer>
      <button
        class="btn-gothic"
        style="border-color: var(--ink-medium)"
        @click="handleCancel"
      >
        {{ state.cancelText }}
      </button>
      <button
        class="btn-gothic"
        :class="`btn-confirm-${state.type}`"
        @click="handleConfirm"
      >
        {{ state.confirmText }}
      </button>
    </template>
  </GothicModal>
</template>

<script setup>
import GothicModal from "./GothicModal.vue";
import { useConfirm } from "../composables/useConfirm";

const { confirmState: state, handleConfirm, handleCancel } = useConfirm();
</script>

<style scoped>
.confirm-message {
  color: var(--ink-light);
  line-height: 1.7;
  font-size: 14px;
  margin: 0;
  white-space: pre-line;
}

.btn-confirm-warning {
  background: var(--cinnabar-dark);
}

.btn-confirm-danger {
  background: var(--cinnabar);
}

.btn-confirm-info {
  background: var(--gold-accent);
  color: var(--bg-dark);
}
</style>
