<template>
  <div class="toast-container">
    <transition-group name="toast">
      <div
        v-for="toast in toastStore.toasts"
        :key="toast.id"
        class="toast gothic-card"
        :class="toast.type"
      >
        <div class="toast-icon">{{ getIcon(toast.type) }}</div>
        <div class="toast-content">
          <p class="toast-message">{{ toast.message }}</p>
        </div>
        <button
          class="toast-close"
          aria-label="关闭通知"
          @click="toastStore.remove(toast.id)"
        >
          ×
        </button>
      </div>
    </transition-group>
  </div>
</template>

<script setup>
import { useToastStore } from "../stores/toast";

const toastStore = useToastStore();

function getIcon(type) {
  const icons = {
    success: "✅",
    error: "❌",
    warning: "⚠️",
    info: "ℹ️",
  };
  return icons[type] || "💀";
}
</script>

<style scoped>
.toast-container {
  position: fixed;
  top: 20px;
  right: 20px;
  z-index: 9999;
  display: flex;
  flex-direction: column;
  gap: 10px;
  max-width: 400px;
}

.toast {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 15px 20px;
  min-width: 300px;
  animation: slideIn 0.3s ease;
}

.toast.success {
  border-color: var(--jade-green);
  background: linear-gradient(
    135deg,
    rgba(42, 104, 66, 0.2),
    var(--bg-secondary)
  );
}

.toast.error {
  border-color: var(--cinnabar);
  background: linear-gradient(
    135deg,
    rgba(184, 50, 40, 0.2),
    var(--bg-secondary)
  );
}

.toast.warning {
  border-color: var(--gold-accent);
  background: linear-gradient(
    135deg,
    rgba(160, 120, 40, 0.2),
    var(--bg-secondary)
  );
}

.toast-icon {
  font-size: 24px;
}

.toast-content {
  flex: 1;
}

.toast-message {
  color: var(--paper-white);
  margin: 0;
}

.toast-close {
  background: none;
  border: none;
  color: var(--ink-light);
  font-size: 24px;
  cursor: pointer;
  padding: 0;
  width: 24px;
  height: 24px;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: color 0.3s;
}

.toast-close:hover {
  color: var(--cinnabar);
}

.toast-enter-active,
.toast-leave-active {
  transition: all 0.3s ease;
}

.toast-enter-from {
  opacity: 0;
  transform: translateX(100px);
}

.toast-leave-to {
  opacity: 0;
  transform: translateX(100px);
}
</style>
