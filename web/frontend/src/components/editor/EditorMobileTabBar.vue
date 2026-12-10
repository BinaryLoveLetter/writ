<template>
  <div class="mobile-tab-bar">
    <button
      class="mobile-tab"
      :class="{ active: activeTab === 'editor' }"
      aria-label="编辑"
      @click="$emit('update:active-tab', 'editor')"
    >
      ✍️ 编辑
    </button>
    <button
      class="mobile-tab"
      :class="{ active: activeTab === 'chapters' }"
      aria-label="章节"
      @click="$emit('update:active-tab', 'chapters')"
    >
      📋 章节
    </button>
    <button
      class="mobile-tab"
      :class="{ active: activeTab === 'ai' }"
      aria-label="AI助手"
      @click="$emit('open-ai')"
    >
      🤖 AI
    </button>
  </div>
</template>

<script setup>
defineProps({
  activeTab: {
    type: String,
    default: "editor",
  },
});

defineEmits(["update:active-tab", "open-ai"]);
</script>

<style scoped>
@media (max-width: 1200px) {
  .mobile-tab-bar {
    display: flex;
    position: fixed;
    bottom: 0;
    left: 0;
    right: 0;
    height: 60px;
    background: var(--bg-dark);
    border-top: 1px solid var(--border-gold);
    z-index: 300;
  }

  .mobile-tab {
    flex: 1;
    background: none;
    border: none;
    color: var(--ink-light);
    font-size: 14px;
    font-family: var(--font-primary);
    cursor: pointer;
    transition: all 0.2s;
    padding: 8px;
  }

  .mobile-tab.active {
    color: var(--gold-accent);
    background: rgba(212, 168, 67, 0.08);
  }
}

@media (min-width: 1201px) {
  .mobile-tab-bar {
    display: none;
  }
}
</style>
