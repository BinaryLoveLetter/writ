<template>
  <div
    v-if="visible"
    class="modal-overlay"
    @click.self="$emit('close')"
    @keydown.escape="$emit('close')"
  >
    <div
      class="modal-content gothic-card"
      role="dialog"
      aria-modal="true"
      aria-label="一键生成小说"
    >
      <FullNovelGeneratorHeader @close="$emit('close')" />

      <slot />

      <FullNovelGeneratorFooter
        :is-generating="isGenerating"
        :is-valid="isValid"
        :show-progress-panel="showProgressPanel"
        @close="$emit('close')"
        @start-generation="$emit('start-generation')"
      />
    </div>
  </div>
</template>

<script setup>
import FullNovelGeneratorFooter from "./FullNovelGeneratorFooter.vue";
import FullNovelGeneratorHeader from "./FullNovelGeneratorHeader.vue";

defineProps({
  isGenerating: { type: Boolean, default: false },
  isValid: { type: Boolean, default: false },
  showProgressPanel: { type: Boolean, default: false },
  visible: { type: Boolean, default: false },
});

defineEmits(["close", "start-generation"]);
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.85);
  backdrop-filter: blur(6px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 9999;
}

.modal-content {
  width: 92%;
  max-width: 800px;
  max-height: 90vh;
  overflow-y: auto;
  padding: 28px;
}
</style>
