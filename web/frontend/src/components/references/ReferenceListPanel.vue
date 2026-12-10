<template>
  <div ref="scrollContainer" class="ref-list-container" @scroll="handleScroll">
    <div class="ref-list-header">
      <span class="col-title">标题</span>
      <span class="col-author">作者</span>
      <span class="col-words">字数</span>
      <span class="col-chapters">章节</span>
      <span class="col-genre">题材</span>
      <span class="col-status">状态</span>
      <span class="col-actions">操作</span>
    </div>

    <ReferenceListRow
      v-for="reference in references"
      :key="reference.id"
      :reference="reference"
      :analyzing-ref-id="analyzingRefId"
      :is-deep-analyzed="isDeepAnalyzed"
      @preview-reference="$emit('preview-reference', $event)"
      @deep-analyze="$emit('deep-analyze', $event)"
      @edit-tags="(target, field) => $emit('edit-tags', target, field)"
      @delete-reference="$emit('delete-reference', $event)"
    />

    <div v-if="loading" class="scroll-loading">⏳ 加载中...</div>
    <div v-else-if="!hasMore" class="scroll-end">
      共 {{ totalCount }} 部典籍
    </div>
  </div>
</template>

<script setup>
import { ref } from "vue";
import ReferenceListRow from "./ReferenceListRow.vue";

defineProps({
  references: {
    type: Array,
    default: () => [],
  },
  loading: {
    type: Boolean,
    default: false,
  },
  hasMore: {
    type: Boolean,
    default: false,
  },
  totalCount: {
    type: Number,
    default: 0,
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

const emit = defineEmits([
  "scroll-near-end",
  "preview-reference",
  "deep-analyze",
  "edit-tags",
  "delete-reference",
]);

const scrollContainer = ref(null);

function handleScroll() {
  emit("scroll-near-end", scrollContainer.value);
}
</script>

<style scoped>
.ref-list-container {
  max-height: calc(100vh - 260px);
  overflow-y: auto;
  border: 1px solid var(--border-gold);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.15);
}

.ref-list-header {
  display: grid;
  grid-template-columns: 1fr 80px 60px 50px 100px 40px 90px;
  gap: 4px;
  padding: 8px 12px;
  background: rgba(212, 168, 67, 0.1);
  border-bottom: 1px solid var(--border-gold);
  font-size: 11px;
  font-weight: bold;
  color: var(--gold-light);
  text-transform: uppercase;
  letter-spacing: 0.5px;
  position: sticky;
  top: 0;
  z-index: 1;
}

.col-title {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-weight: 500;
}

.col-status {
  text-align: center;
}

.col-actions {
  text-align: center;
}

.scroll-loading,
.scroll-end {
  text-align: center;
  padding: 12px;
  font-size: 12px;
  color: var(--ink-light);
}

.scroll-end {
  color: var(--gold-light);
  opacity: 0.6;
}
</style>
