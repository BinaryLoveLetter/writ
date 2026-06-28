<template>
  <GothicModal
    :model-value="modelValue"
    title="✏️ 编辑小说"
    @update:model-value="$emit('update:modelValue', $event)"
  >
    <div class="form-group">
      <label>标题 *</label>
      <input
        :value="novel.title || ''"
        class="input-gothic"
        placeholder="输入小说标题..."
        @input="updateNovelField('title', $event.target.value)"
      />
    </div>

    <div class="form-group">
      <label>作者</label>
      <input
        :value="novel.author || ''"
        class="input-gothic"
        placeholder="您的笔名..."
        @input="updateNovelField('author', $event.target.value)"
      />
    </div>

    <div class="form-group">
      <label>类型（可多选）</label>
      <NovelGenreSelector
        :custom-genre="customGenre"
        custom-placeholder="输入自定义类型..."
        :preset-genres="presetGenres"
        :selected-genres="novel.genres || []"
        @add-custom-genre="$emit('add-custom-genre')"
        @remove-genre="$emit('remove-genre', $event)"
        @toggle-genre="$emit('toggle-genre', $event)"
        @update-custom-genre="$emit('update-custom-genre', $event)"
      />
    </div>

    <div class="form-group">
      <label>结尾文体（纪实模式开关）</label>
      <select
        :value="novel.ending_style || ''"
        class="input-gothic"
        data-testid="edit-novel-ending-style"
        @change="updateNovelField('ending_style', $event.target.value)"
      >
        <option value="">默认（网文模式）</option>
        <option value="万物拟人暗喻">万物拟人暗喻（纪实模式）</option>
      </select>
    </div>

    <template #footer>
      <button
        class="btn-gothic"
        :disabled="!novel.title?.trim()"
        aria-label="保存"
        @click="$emit('save')"
      >
        保存
      </button>
      <button
        class="btn-gothic cancel-btn"
        aria-label="取消"
        @click="$emit('close')"
      >
        取消
      </button>
    </template>
  </GothicModal>
</template>

<script setup>
import GothicModal from "../GothicModal.vue";
import NovelGenreSelector from "./NovelGenreSelector.vue";

defineProps({
  customGenre: {
    type: String,
    default: "",
  },
  modelValue: {
    type: Boolean,
    default: false,
  },
  novel: {
    type: Object,
    required: true,
  },
  presetGenres: {
    type: Array,
    required: true,
  },
});

const emit = defineEmits([
  "add-custom-genre",
  "close",
  "remove-genre",
  "save",
  "toggle-genre",
  "update-custom-genre",
  "update-novel-field",
  "update:modelValue",
]);

function updateNovelField(field, value) {
  emit("update-novel-field", { field, value });
}
</script>

<style scoped>
.form-group {
  margin-bottom: 20px;
}

.form-group label {
  display: block;
  color: var(--ink-light);
  margin-bottom: 8px;
  font-size: 14px;
  font-weight: 500;
  letter-spacing: 1px;
}

.input-gothic {
  width: 100%;
  padding: 12px;
  background: var(--bg-tertiary);
  border: 1px solid var(--border-gold);
  color: var(--paper-white);
  border-radius: 4px;
  font-size: 14px;
  transition: all 0.3s;
}

.input-gothic:focus {
  outline: none;
  border-color: var(--gold-accent);
  box-shadow: 0 0 0 3px rgba(212, 168, 67, 0.1);
}

.input-gothic::placeholder {
  color: var(--ink-medium);
}

.btn-gothic {
  padding: 10px 20px;
  background: var(--cinnabar-dark);
  border: 1px solid var(--cinnabar);
  color: var(--paper-light);
  border-radius: 4px;
  cursor: pointer;
  font-size: 14px;
  transition: all 0.3s;
}

.btn-gothic:hover:not(:disabled) {
  background: var(--cinnabar);
  box-shadow: 0 5px 15px rgba(194, 58, 43, 0.35);
}

.btn-gothic:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.cancel-btn {
  border-color: var(--ink-medium);
}
</style>
