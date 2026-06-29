<template>
  <div class="step-create">
    <div class="form-group">
      <label>书卷标题</label>
      <input
        :value="quickNovel.title"
        class="input-gothic"
        placeholder="输入小说标题"
        @input="$emit('update-quick-novel-field', 'title', $event.target.value)"
      />
    </div>
    <div class="form-group">
      <label>作者</label>
      <input
        :value="quickNovel.author"
        class="input-gothic"
        placeholder="输入作者名（可选）"
        @input="
          $emit('update-quick-novel-field', 'author', $event.target.value)
        "
      />
    </div>
    <div class="form-group">
      <label>类型</label>
      <div class="quick-genres">
        <span
          v-for="genre in presetGenres"
          :key="genre"
          :class="[
            'quick-genre-tag',
            { selected: quickNovel.genres.includes(genre) },
          ]"
          @click="$emit('toggle-genre', genre)"
          >{{ genre }}</span
        >
      </div>
    </div>
    <div class="modal-actions">
      <button class="btn-gothic" @click="$emit('back')">返回</button>
      <button
        class="btn-gothic btn-primary"
        :disabled="!quickNovel.title.trim()"
        @click="$emit('create-and-generate')"
      >
        🚀 创建并生成
      </button>
    </div>
  </div>
</template>

<script setup>
defineProps({
  presetGenres: {
    type: Array,
    default: () => [],
  },
  quickNovel: {
    type: Object,
    required: true,
  },
});

defineEmits([
  "back",
  "create-and-generate",
  "toggle-genre",
  "update-quick-novel-field",
]);
</script>

<style scoped>
.form-group {
  margin-bottom: 16px;
}

.form-group label {
  display: block;
  color: var(--ink-light);
  margin-bottom: 6px;
  font-size: 13px;
  letter-spacing: 1px;
}

.quick-genres {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.quick-genre-tag {
  padding: 5px 12px;
  background: var(--bg-tertiary);
  border: 1px solid var(--border-ink);
  border-radius: 4px;
  font-size: 12px;
  color: var(--ink-light);
  cursor: pointer;
  transition: all 0.2s;
  user-select: none;
}

.quick-genre-tag:hover {
  border-color: var(--cinnabar);
  color: var(--paper-white);
}

.quick-genre-tag.selected {
  background: var(--cinnabar-dark);
  border-color: var(--cinnabar);
  color: var(--paper-light);
}

.modal-actions {
  display: flex;
  gap: 12px;
  justify-content: flex-end;
  margin-top: 24px;
}

.btn-primary {
  background: linear-gradient(135deg, var(--cinnabar-dark), var(--cinnabar));
  border-color: var(--cinnabar);
}

.btn-primary:hover:not(:disabled) {
  background: var(--cinnabar);
  box-shadow: 0 4px 16px rgba(194, 58, 43, 0.3);
}
</style>
