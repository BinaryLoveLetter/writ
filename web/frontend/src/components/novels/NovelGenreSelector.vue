<template>
  <div class="genre-selector">
    <div class="genre-tags">
      <span
        v-for="genre in presetGenres"
        :key="genre.value"
        class="genre-tag"
        :class="{ selected: selectedGenres.includes(genre.value) }"
        @click="$emit('toggle-genre', genre.value)"
      >
        {{ genre.label }}
      </span>
    </div>

    <div class="custom-genre-input">
      <input
        :value="customGenre"
        class="input-gothic"
        :data-testid="customGenreTestId"
        :placeholder="customPlaceholder"
        @input="$emit('update-custom-genre', $event.target.value)"
        @keyup.enter="$emit('add-custom-genre')"
      />
      <button
        class="btn-small"
        :data-testid="addGenreTestId"
        aria-label="添加自定义类型"
        @click="$emit('add-custom-genre')"
      >
        ➕ 添加
      </button>
    </div>

    <div v-if="selectedGenres.length > 0" class="selected-genres">
      <span>已选：</span>
      <span
        v-for="(genre, index) in selectedGenres"
        :key="index"
        class="selected-tag"
      >
        {{ genre }}
        <button
          class="remove-btn"
          aria-label="移除类型"
          @click="$emit('remove-genre', index)"
        >
          ×
        </button>
      </span>
      <button
        v-if="showQuickSetup"
        class="btn-quick-setup"
        aria-label="快速配置"
        @click="$emit('quick-setup')"
      >
        ⚡ 快速配置
      </button>
    </div>

    <div v-if="quickSetupData" class="quick-setup-preview">
      <span class="qs-label">📋 推荐配置：</span>
      <span class="qs-item"
        >风格: {{ quickSetupData.recommended_writing_style }}</span
      >
      <span class="qs-item"
        >结构: {{ quickSetupData.recommended_plot_structure }}</span
      >
      <span class="qs-item"
        >节奏: {{ quickSetupData.recommended_thrill_density }}</span
      >
      <span v-if="quickSetupData.recommended_quality_threshold" class="qs-item"
        >质量: {{ quickSetupData.recommended_quality_threshold }}</span
      >
      <span v-if="quickSetupData.recommended_volume_preset" class="qs-item"
        >卷预设: {{ quickSetupData.recommended_volume_preset }}</span
      >
    </div>
  </div>
</template>

<script setup>
defineProps({
  addGenreTestId: {
    type: String,
    default: null,
  },
  customGenre: {
    type: String,
    default: "",
  },
  customGenreTestId: {
    type: String,
    default: null,
  },
  customPlaceholder: {
    type: String,
    default: "输入自定义类型...",
  },
  presetGenres: {
    type: Array,
    required: true,
  },
  quickSetupData: {
    type: Object,
    default: null,
  },
  selectedGenres: {
    type: Array,
    default: () => [],
  },
  showQuickSetup: {
    type: Boolean,
    default: false,
  },
});

defineEmits([
  "add-custom-genre",
  "quick-setup",
  "remove-genre",
  "toggle-genre",
  "update-custom-genre",
]);
</script>

<style scoped>
.genre-selector {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.genre-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.genre-tag {
  background: rgba(194, 58, 43, 0.2);
  color: var(--cinnabar);
  padding: 4px 12px;
  border-radius: 12px;
  font-size: 12px;
  border: 1px solid var(--border-gold);
  cursor: pointer;
  transition: all 0.3s;
}

.genre-tag:hover {
  background: rgba(194, 58, 43, 0.3);
  border-color: var(--cinnabar);
  transform: translateY(-1px);
}

.genre-tag.selected {
  background: var(--cinnabar-dark);
  color: var(--paper-light);
  border-color: var(--cinnabar);
  box-shadow: 0 0 8px rgba(194, 58, 43, 0.3);
}

.custom-genre-input {
  display: flex;
  gap: 8px;
  align-items: center;
}

.selected-genres {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  align-items: center;
  padding: 8px 12px;
  background: rgba(0, 0, 0, 0.2);
  border-radius: 4px;
  border: 1px solid var(--border-ink);
}

.selected-genres > span:first-child {
  color: var(--ink-medium);
  font-size: 12px;
}

.selected-tag {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 8px;
  background: var(--cinnabar-dark);
  color: var(--paper-light);
  border-radius: 3px;
  font-size: 12px;
}

.remove-btn {
  background: none;
  border: none;
  color: var(--paper-light);
  cursor: pointer;
  font-size: 16px;
  line-height: 1;
  padding: 0;
  width: 16px;
  height: 16px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  transition: background 0.2s;
}

.remove-btn:hover {
  background: rgba(0, 0, 0, 0.3);
}

.btn-quick-setup {
  padding: 4px 10px;
  background: rgba(212, 168, 67, 0.15);
  border: 1px solid var(--gold-accent);
  color: var(--gold-light);
  border-radius: 4px;
  cursor: pointer;
  font-size: 12px;
  transition: all 0.3s;
  white-space: nowrap;
}

.btn-quick-setup:hover {
  background: rgba(212, 168, 67, 0.25);
  box-shadow: 0 0 8px rgba(212, 168, 67, 0.2);
}

.quick-setup-preview {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
  padding: 8px 12px;
  background: rgba(212, 168, 67, 0.08);
  border: 1px solid var(--border-gold);
  border-radius: 4px;
  margin-top: 4px;
}

.qs-label {
  color: var(--gold-light);
  font-size: 12px;
  font-weight: 500;
}

.qs-item {
  padding: 2px 8px;
  background: rgba(212, 168, 67, 0.12);
  border-radius: 3px;
  font-size: 11px;
  color: var(--ink-light);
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

.btn-small {
  flex: 0 0 auto;
  padding: 8px 12px;
  background: var(--bg-tertiary);
  border: 1px solid var(--border-gold);
  color: var(--ink-light);
  border-radius: 4px;
  cursor: pointer;
  font-size: 13px;
  transition: all 0.3s;
}

.btn-small:hover {
  background: var(--cinnabar-dark);
  color: var(--paper-light);
  border-color: var(--cinnabar);
}
</style>
