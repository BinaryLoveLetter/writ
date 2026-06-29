<template>
  <div class="sidebar-footer">
    <button
      class="btn-theme"
      :title="isDark ? '切换亮色' : '切换暗色'"
      aria-label="切换主题"
      @click="$emit('toggle-theme')"
    >
      {{ isDark ? "☀️" : "🌙" }}
    </button>
    <button
      v-if="showBackBtn"
      class="btn-back"
      aria-label="返回"
      @click="$emit('back')"
    >
      <span class="back-arrow">◂</span> 返回
    </button>
  </div>
</template>

<script setup>
defineProps({
  isDark: {
    type: Boolean,
    default: true,
  },
  showBackBtn: {
    type: Boolean,
    default: false,
  },
});

defineEmits(["toggle-theme", "back"]);
</script>

<style scoped>
.sidebar-footer {
  padding: 10px 8px;
  width: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
}

.btn-theme {
  background: none;
  border: 1px solid var(--border-ink);
  color: var(--ink-light);
  padding: 6px 10px;
  border-radius: 4px;
  cursor: pointer;
  font-size: 16px;
  transition: all 0.3s;
  width: 100%;
}

.btn-theme:hover {
  border-color: var(--gold-accent);
  background: rgba(212, 168, 67, 0.06);
  box-shadow: 0 0 8px rgba(212, 168, 67, 0.1);
}

.btn-back {
  background: none;
  border: 1px solid var(--border-ink);
  color: var(--ink-light);
  padding: 8px 12px;
  border-radius: 4px;
  cursor: pointer;
  font-size: 11px;
  font-family: var(--font-primary);
  transition: all 0.3s;
  width: 100%;
  letter-spacing: 1px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 4px;
}

.btn-back:hover {
  border-color: var(--gold-accent);
  color: var(--gold-light);
  background: rgba(212, 168, 67, 0.06);
  box-shadow: 0 0 8px rgba(212, 168, 67, 0.1);
}

.back-arrow {
  font-size: 14px;
}
</style>
