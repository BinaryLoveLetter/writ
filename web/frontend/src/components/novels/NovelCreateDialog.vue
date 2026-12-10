<template>
  <GothicModal
    :model-value="modelValue"
    title="✨ 创建新小说"
    @update:model-value="$emit('update:modelValue', $event)"
  >
    <div class="form-group">
      <label>标题 *</label>
      <input
        :value="createForm.title"
        class="input-gothic"
        data-testid="create-novel-title"
        placeholder="输入小说标题..."
        @input="updateCreateField('title', $event.target.value)"
        @keyup.enter="$emit('create')"
      />
    </div>

    <div class="form-group">
      <label>作者</label>
      <input
        :value="createForm.author"
        class="input-gothic"
        data-testid="create-novel-author"
        placeholder="您的笔名..."
        @input="updateCreateField('author', $event.target.value)"
      />
    </div>

    <div class="form-group">
      <label>类型（可多选，也可自定义输入）</label>
      <NovelGenreSelector
        :custom-genre="customGenre"
        custom-genre-test-id="create-novel-custom-genre"
        add-genre-test-id="create-novel-add-genre"
        custom-placeholder="输入自定义类型（如：赛博朋克、废土...）"
        :preset-genres="presetGenres"
        :quick-setup-data="quickSetupData"
        :selected-genres="createForm.genres"
        :show-quick-setup="createForm.genres.length > 0 && !quickSetupData"
        @add-custom-genre="$emit('add-custom-genre')"
        @quick-setup="$emit('quick-setup')"
        @remove-genre="$emit('remove-genre', $event)"
        @toggle-genre="$emit('toggle-genre', $event)"
        @update-custom-genre="$emit('update-custom-genre', $event)"
      />
    </div>

    <div class="form-group">
      <label>结尾文体（传统文学书模式开关）</label>
      <textarea
        :value="createForm.ending_style"
        class="input-gothic"
        data-testid="create-novel-ending-style"
        rows="3"
        placeholder="留空=网文模式（走原逻辑）。非空=传统文学书模式，请用自然语言描述你想要的文体风格（如：古典白话章回体、红楼梦式婉约、三国演义式宏大叙事等），LLM 会理解并执行，每章结尾按此文体收束。"
        @input="updateCreateField('ending_style', $event.target.value)"
      ></textarea>
    </div>

    <div class="form-group">
      <NovelReferenceSettings
        :novel="createForm"
        id-prefix="create-novel-reference"
        @update-field="$emit('update-create-field', $event)"
      />
    </div>

    <NovelVariantSelector
      :can-generate="createForm.title.trim() && createForm.genres.length > 0"
      :selected-variant="selectedVariant"
      :variant-loading="variantLoading"
      :variants="variants"
      @generate="$emit('generate-variants')"
      @select="$emit('select-variant', $event)"
    />

    <p
      v-if="saveError"
      id="create-novel-save-error"
      class="form-error"
      role="alert"
    >
      {{ saveError }}
    </p>

    <template #footer>
      <button
        class="btn-gothic"
        data-testid="create-novel-submit"
        :disabled="!createForm.title.trim()"
        :aria-describedby="saveError ? 'create-novel-save-error' : undefined"
        aria-label="创建"
        @click="$emit('create')"
      >
        ✨ 创建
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
import NovelReferenceSettings from "./NovelReferenceSettings.vue";
import NovelVariantSelector from "./NovelVariantSelector.vue";

defineProps({
  saveError: { type: String, default: "" },
  createForm: {
    type: Object,
    required: true,
  },
  customGenre: {
    type: String,
    default: "",
  },
  modelValue: {
    type: Boolean,
    default: false,
  },
  presetGenres: {
    type: Array,
    required: true,
  },
  quickSetupData: {
    type: Object,
    default: null,
  },
  selectedVariant: {
    type: Object,
    default: null,
  },
  variantLoading: {
    type: Boolean,
    default: false,
  },
  variants: {
    type: Array,
    default: () => [],
  },
});

const emit = defineEmits([
  "add-custom-genre",
  "close",
  "create",
  "generate-variants",
  "quick-setup",
  "remove-genre",
  "select-variant",
  "toggle-genre",
  "update-create-field",
  "update-custom-genre",
  "update:modelValue",
]);

function updateCreateField(field, value) {
  emit("update-create-field", { field, value });
}
</script>

<style scoped>
.form-group {
  margin-bottom: 20px;
}

.form-error {
  color: var(--paper-white);
  font-size: 13px;
  line-height: 1.6;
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
