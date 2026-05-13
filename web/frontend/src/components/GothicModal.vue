<template>
  <teleport to="body">
    <div
      v-if="modelValue"
      class="modal-overlay"
      @click.self="closable && close()"
    >
      <div
        ref="modalRef"
        class="modal-content gothic-card"
        :style="{ maxWidth: maxWidth }"
        role="dialog"
        aria-modal="true"
        :aria-label="title"
        @keydown.escape.stop="closable && close()"
      >
        <div class="modal-header">
          <h3>{{ title }}</h3>
          <button
            v-if="closable"
            class="modal-close"
            aria-label="关闭对话框"
            @click="close"
          >
            ×
          </button>
        </div>
        <div class="modal-body">
          <slot />
        </div>
        <div v-if="$slots.footer" class="modal-footer">
          <slot name="footer" />
        </div>
      </div>
    </div>
  </teleport>
</template>

<script setup>
import { ref, watch, nextTick, onUnmounted } from "vue";

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  title: { type: String, default: "" },
  maxWidth: { type: String, default: "600px" },
  closable: { type: Boolean, default: true },
});

const emit = defineEmits(["update:modelValue"]);
const modalRef = ref(null);
let previouslyFocused = null;

function close() {
  emit("update:modelValue", false);
}

function trapFocus(e) {
  if (!modalRef.value) return;
  const focusable = modalRef.value.querySelectorAll(
    'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])',
  );
  if (focusable.length === 0) return;

  const first = focusable[0];
  const last = focusable[focusable.length - 1];

  if (e.shiftKey) {
    if (document.activeElement === first) {
      e.preventDefault();
      last.focus();
    }
  } else {
    if (document.activeElement === last) {
      e.preventDefault();
      first.focus();
    }
  }
}

watch(
  () => props.modelValue,
  async (val) => {
    if (val) {
      previouslyFocused = document.activeElement;
      await nextTick();
      if (modalRef.value) {
        const firstFocusable = modalRef.value.querySelector(
          'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])',
        );
        if (firstFocusable) firstFocusable.focus();
      }
      document.addEventListener("keydown", trapFocus);
    } else {
      document.removeEventListener("keydown", trapFocus);
      if (previouslyFocused) {
        previouslyFocused.focus();
        previouslyFocused = null;
      }
    }
  },
);

onUnmounted(() => {
  document.removeEventListener("keydown", trapFocus);
});
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.7);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
  animation: gm-fadeIn 0.2s ease;
}

.modal-content {
  width: 90%;
  max-height: 85vh;
  overflow-y: auto;
  animation: gm-slideUp 0.3s ease;
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 20px 24px;
  border-bottom: 1px solid var(--border-ink);
}

.modal-header h3 {
  color: var(--paper-white);
  margin: 0;
  font-size: 18px;
}

.modal-close {
  background: none;
  border: none;
  color: var(--ink-light);
  font-size: 28px;
  cursor: pointer;
  padding: 0;
  width: 32px;
  height: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: color 0.3s;
}

.modal-close:hover {
  color: var(--cinnabar);
}

.modal-body {
  padding: 24px;
}

.modal-footer {
  padding: 16px 24px;
  border-top: 1px solid var(--border-ink);
  display: flex;
  justify-content: flex-end;
  gap: 12px;
}

@keyframes gm-fadeIn {
  from {
    opacity: 0;
  }
  to {
    opacity: 1;
  }
}

@keyframes gm-slideUp {
  from {
    opacity: 0;
    transform: translateY(20px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}
</style>
