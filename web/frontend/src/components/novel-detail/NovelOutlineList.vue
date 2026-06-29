<template>
  <div class="outline-list">
    <div v-for="(outline, idx) in outlines" :key="idx" class="outline-item">
      <div class="outline-header">
        <span class="outline-chapter">第{{ outline.chapter_number }}章</span>
        <input
          :value="outline.title"
          class="outline-title-input"
          placeholder="章节标题"
          @input="
            $emit('update:outline-field', {
              outline,
              field: 'title',
              value: $event.target.value,
            })
          "
        />
        <div class="outline-actions">
          <button
            class="btn-gothic btn-small"
            aria-label="保存大纲"
            @click="$emit('save-outline', outline)"
          >
            💾 保存
          </button>
          <button
            class="btn-gothic btn-small btn-danger"
            aria-label="删除大纲"
            @click="$emit('delete-outline', outline)"
          >
            🗑️
          </button>
        </div>
      </div>
      <textarea
        :value="outline.outline"
        class="outline-textarea"
        placeholder="输入本章大纲内容..."
        rows="3"
        @input="
          $emit('update:outline-field', {
            outline,
            field: 'outline',
            value: $event.target.value,
          })
        "
      ></textarea>
    </div>
  </div>
</template>

<script setup>
defineProps({
  outlines: { type: Array, default: () => [] },
});

defineEmits(["update:outline-field", "save-outline", "delete-outline"]);
</script>

<style scoped>
.outline-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.outline-item {
  padding: 14px;
  border: 1px solid var(--border-cinnabar);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.18);
}

.outline-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 8px;
}

.outline-chapter {
  color: var(--cinnabar);
  font-weight: 600;
  min-width: 64px;
}

.outline-title-input,
.outline-textarea {
  width: 100%;
  background: var(--bg-dark);
  border: 1px solid var(--border-cinnabar);
  color: var(--paper-white);
  border-radius: 4px;
  padding: 8px;
  font-family: var(--font-primary);
}

.outline-title-input {
  flex: 1;
}

.outline-textarea {
  resize: vertical;
  min-height: 70px;
}

.outline-actions {
  display: flex;
  gap: 8px;
}

.btn-danger {
  border-color: #ff4444;
  color: #ff4444;
}
</style>
