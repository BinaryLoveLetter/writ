<template>
  <div class="editor-topbar">
    <div class="topbar-left">
      <button
        class="btn-gothic btn-small"
        aria-label="返回"
        @click="$emit('back')"
      >
        ← 返回
      </button>
      <h2 v-if="currentChapter" class="title-gothic">
        {{ currentChapter.title }}
      </h2>
      <h2 v-else class="title-gothic">✍️ 创作编辑器</h2>
    </div>
    <div class="topbar-right">
      <span class="word-count">字数: {{ contentLength }}</span>
      <button
        class="btn-gothic btn-primary"
        data-testid="save-chapter"
        aria-label="保存"
        @click="$emit('save')"
      >
        💾 保存
      </button>
      <button
        class="btn-gothic"
        data-testid="toggle-ai-panel"
        aria-label="AI助手"
        @click="$emit('toggle-ai')"
      >
        🤖 AI助手
      </button>
    </div>
  </div>
</template>

<script setup>
defineProps({
  currentChapter: { type: Object, default: null },
  contentLength: { type: Number, default: 0 },
});

defineEmits(["back", "save", "toggle-ai"]);
</script>

<style scoped>
.editor-topbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
  padding: 12px 16px;
  background: var(--bg-secondary);
  border: 1px solid var(--border-ink);
  border-radius: 8px;
}

.topbar-left {
  display: flex;
  align-items: center;
  gap: 16px;
}

.topbar-left h2 {
  margin: 0;
  font-size: 18px;
}

.topbar-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.word-count {
  color: var(--ink-light);
  font-size: 13px;
}
</style>
