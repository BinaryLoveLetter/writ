<template>
  <transition name="fade">
    <div v-if="visible" class="save-indicator" :class="status" role="status">
      <span class="indicator-icon">{{ icon }}</span>
      <span class="indicator-text">{{ text }}</span>
    </div>
  </transition>
</template>

<script setup>
import { ref, watch, computed } from "vue";

const props = defineProps({
  status: {
    type: String,
    default: "saved", // saved/saving/unsaved/error
    validator: (value) =>
      ["saved", "saving", "unsaved", "error"].includes(value),
  },
});

const visible = ref(false);
const autoHideTimer = ref(null);

const iconMap = {
  saved: "✅",
  saving: "⏳",
  unsaved: "✏️",
  error: "❌",
};

const textMap = {
  saved: "已自动保存",
  saving: "保存中...",
  unsaved: "未保存",
  error: "保存失败",
};

const icon = computed(() => iconMap[props.status] || "✅");
const text = computed(() => textMap[props.status] || "");

watch(
  () => props.status,
  (newStatus) => {
    visible.value = true;

    // 清除之前的定时器
    if (autoHideTimer.value) {
      clearTimeout(autoHideTimer.value);
    }

    // 成功状态3秒后隐藏
    if (newStatus === "saved") {
      autoHideTimer.value = setTimeout(() => {
        visible.value = false;
      }, 3000);
    }

    // 错误状态5秒后隐藏
    if (newStatus === "error") {
      autoHideTimer.value = setTimeout(() => {
        visible.value = false;
      }, 5000);
    }
  },
  { immediate: true },
);
</script>

<style scoped>
.save-indicator {
  position: fixed;
  bottom: 30px;
  right: 30px;
  padding: 12px 20px;
  border-radius: 8px;
  background: linear-gradient(135deg, var(--bg-secondary), var(--bg-tertiary));
  border: 2px solid var(--border-cinnabar);
  box-shadow:
    0 4px 12px rgba(0, 0, 0, 0.4),
    var(--shadow-cinnabar);
  display: flex;
  align-items: center;
  gap: 10px;
  z-index: 1000;
  animation: slideInRight 0.3s ease-out;
}

@keyframes slideInRight {
  from {
    transform: translateX(100px);
    opacity: 0;
  }
  to {
    transform: translateX(0);
    opacity: 1;
  }
}

.indicator-icon {
  font-size: 20px;
}

.indicator-text {
  color: var(--ink-light);
  font-size: 14px;
  white-space: nowrap;
}

/* 不同状态的样式 */
.save-indicator.saved {
  border-color: #2d5016;
}

.save-indicator.saving {
  border-color: var(--cinnabar);
}

.save-indicator.unsaved {
  border-color: #d4a017;
}

.save-indicator.error {
  border-color: var(--cinnabar-light);
  animation: shake 0.5s ease-in-out;
}

@keyframes shake {
  0%,
  100% {
    transform: translateX(0);
  }
  25% {
    transform: translateX(-5px);
  }
  75% {
    transform: translateX(5px);
  }
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.3s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

@media (max-width: 768px) {
  .save-indicator {
    bottom: 20px;
    right: 20px;
    left: 20px;
    justify-content: center;
  }
}
</style>
