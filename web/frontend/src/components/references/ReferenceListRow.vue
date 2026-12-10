<template>
  <div class="ref-list-row" @click="$emit('preview-reference', reference)">
    <span class="col-title" :title="reference.title">
      {{ reference.title }}
    </span>
    <span class="col-author">{{ reference.author || "匿名" }}</span>
    <span class="col-words">{{ formatWordCount(reference.word_count) }}</span>
    <span class="col-chapters">{{ reference.chapter_count || "-" }}</span>
    <span class="col-genre">
      <span
        v-if="reference.plot_types"
        class="tag-mini"
        @click.stop="$emit('edit-tags', reference, 'plot_types')"
      >
        {{ reference.plot_types }}
      </span>
      <span
        v-else
        class="tag-add"
        @click.stop="$emit('edit-tags', reference, 'plot_types')"
      >
        +题材
      </span>
    </span>
    <span class="col-status">
      <span
        v-if="reference.analysis_status === 'analyzing'"
        class="status-analyzing"
      >
        ⏳
      </span>
      <span
        v-else-if="
          reference.analysis_status === 'completed' && isDeepAnalyzed(reference)
        "
        class="status-done"
      >
        🔬
      </span>
      <span
        v-else-if="reference.analysis_status === 'failed'"
        class="status-fail"
      >
        ❌
      </span>
      <span v-else class="status-pending">○</span>
    </span>
    <span class="col-actions" @click.stop>
      <button
        class="action-btn"
        title="预览全文"
        @click="$emit('preview-reference', reference)"
      >
        👁️
      </button>
      <button
        class="action-btn"
        :disabled="
          analyzingRefId === reference.id ||
          reference.analysis_status === 'analyzing'
        "
        title="深挖风格"
        @click="$emit('deep-analyze', reference)"
      >
        🔬
      </button>
      <button
        class="action-btn"
        title="编辑标签"
        @click="$emit('edit-tags', reference, 'tags')"
      >
        🏷️
      </button>
      <button
        class="action-btn action-delete"
        title="删除"
        @click="$emit('delete-reference', reference.id)"
      >
        🗑️
      </button>
    </span>
  </div>
</template>

<script setup>
defineProps({
  reference: {
    type: Object,
    required: true,
  },
  analyzingRefId: {
    type: [Number, String],
    default: null,
  },
  isDeepAnalyzed: {
    type: Function,
    required: true,
  },
});

defineEmits([
  "preview-reference",
  "deep-analyze",
  "edit-tags",
  "delete-reference",
]);

function formatWordCount(wordCount) {
  return wordCount ? `${(wordCount / 10000).toFixed(1)}万` : "-";
}
</script>

<style scoped>
.ref-list-row {
  display: grid;
  grid-template-columns: 1fr 80px 60px 50px 100px 40px 90px;
  gap: 4px;
  padding: 6px 12px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.03);
  font-size: 12px;
  color: var(--paper-white);
  cursor: pointer;
  transition: background 0.15s;
  align-items: center;
}

.ref-list-row:hover {
  background: rgba(212, 168, 67, 0.08);
}

.ref-list-row:nth-child(even) {
  background: rgba(0, 0, 0, 0.1);
}

.ref-list-row:nth-child(even):hover {
  background: rgba(212, 168, 67, 0.08);
}

.col-title {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-weight: 500;
}

.col-author {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: var(--ink-light);
  font-size: 11px;
}

.col-words,
.col-chapters {
  text-align: center;
  color: var(--ink-light);
  font-size: 11px;
}

.col-genre {
  overflow: hidden;
}

.col-status {
  text-align: center;
}

.col-actions {
  display: flex;
  gap: 2px;
  justify-content: center;
}

.tag-mini {
  display: inline-block;
  font-size: 10px;
  padding: 1px 5px;
  border-radius: 3px;
  background: rgba(212, 168, 67, 0.15);
  color: var(--gold-light);
  cursor: pointer;
  max-width: 90px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.tag-mini:hover {
  background: rgba(212, 168, 67, 0.3);
}

.tag-add {
  display: inline-block;
  font-size: 10px;
  padding: 1px 5px;
  border-radius: 3px;
  border: 1px dashed rgba(212, 168, 67, 0.3);
  color: var(--ink-light);
  cursor: pointer;
}

.tag-add:hover {
  border-color: var(--gold-light);
  color: var(--gold-light);
}

.status-analyzing {
  color: #ff9800;
}

.status-done {
  color: #4caf50;
}

.status-fail {
  color: #f44336;
}

.status-pending {
  color: var(--ink-light);
  opacity: 0.4;
}

.action-btn {
  background: none;
  border: none;
  cursor: pointer;
  font-size: 13px;
  padding: 2px 4px;
  border-radius: 3px;
  opacity: 0.6;
  transition: opacity 0.15s;
}

.action-btn:hover {
  opacity: 1;
}

.action-btn:disabled {
  opacity: 0.3;
  cursor: not-allowed;
}

.action-delete:hover {
  color: #f44336;
}
</style>
