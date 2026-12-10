<template>
  <div class="action-buttons">
    <button
      class="btn-gothic btn-primary"
      data-testid="enter-editor"
      aria-label="进入编辑器"
      @click="$emit('enter-editor')"
    >
      ✍️ 进入编辑器
    </button>
    <button
      class="btn-gothic"
      data-testid="generate-next-chapter"
      :disabled="generatingChapter"
      aria-label="生成下一章"
      @click="$emit('generate-next-chapter')"
    >
      {{
        generatingChapter
          ? `⏳ 正在生成第${(chapterCount || 0) + 1}章...`
          : "🤖 生成下一章"
      }}
    </button>
    <div v-if="generatingChapter" class="generating-hint">
      AI写作中，预计需要30秒-2分钟，请耐心等待
    </div>
    <button
      class="btn-gothic btn-accent"
      data-testid="open-full-generator"
      aria-label="一键生成全书"
      @click="$emit('open-full-generator')"
    >
      🚀 一键生成全书
    </button>
    <button
      class="btn-gothic btn-small"
      aria-label="编辑小说"
      @click="$emit('edit-novel')"
    >
      ✏️ 编辑
    </button>
    <button
      class="btn-gothic btn-small btn-danger"
      aria-label="删除小说"
      @click="$emit('delete-novel')"
    >
      🗑️ 删除
    </button>
    <button
      class="btn-gothic btn-small"
      data-testid="export-txt"
      :disabled="exportingNovel"
      aria-label="导出TXT"
      @click="$emit('export-novel', 'txt')"
    >
      📄 导出TXT
    </button>
    <button
      class="btn-gothic btn-small"
      :disabled="exportingNovel"
      aria-label="导出Markdown"
      @click="$emit('export-novel', 'markdown')"
    >
      📑 导出MD
    </button>
  </div>
</template>

<script setup>
defineProps({
  chapterCount: { type: Number, default: 0 },
  generatingChapter: { type: Boolean, default: false },
  exportingNovel: { type: Boolean, default: false },
});

defineEmits([
  "enter-editor",
  "generate-next-chapter",
  "open-full-generator",
  "edit-novel",
  "delete-novel",
  "export-novel",
]);
</script>

<style scoped>
.action-buttons {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}

.btn-primary {
  background: linear-gradient(135deg, var(--cinnabar-dark), var(--cinnabar));
  border-color: var(--cinnabar);
}

.btn-danger {
  border-color: #ff4444;
  color: #ff4444;
}

.btn-danger:hover {
  background: rgba(255, 68, 68, 0.1);
}

.generating-hint {
  width: 100%;
  margin-top: 4px;
  font-size: 12px;
  color: var(--text-secondary, #8b7e74);
  font-style: italic;
  display: flex;
  align-items: center;
  gap: 4px;
  animation: fadeIn 0.5s ease;
}

@media (max-width: 768px) {
  .action-buttons {
    flex-direction: column;
  }
}
</style>
