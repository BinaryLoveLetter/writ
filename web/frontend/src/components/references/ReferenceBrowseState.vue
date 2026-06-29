<template>
  <div v-if="loading && references.length === 0" class="loading-container">
    <div class="loading-gothic"></div>
  </div>

  <EmptyState
    v-else-if="references.length === 0"
    icon="📖"
    title="尚无典籍"
    description="点击「批量导入」或「上传TXT」添入藏书阁"
  />

  <ReferenceListPanel
    v-else
    :references="references"
    :loading="listLoading"
    :has-more="hasMore"
    :total-count="totalCount"
    :analyzing-ref-id="analyzingRefId"
    :is-deep-analyzed="isDeepAnalyzed"
    @scroll-near-end="$emit('scroll-near-end', $event)"
    @preview-reference="$emit('preview-reference', $event)"
    @deep-analyze="$emit('deep-analyze', $event)"
    @edit-tags="(reference, field) => $emit('edit-tags', reference, field)"
    @delete-reference="$emit('delete-reference', $event)"
  />
</template>

<script setup>
import EmptyState from "../EmptyState.vue";
import ReferenceListPanel from "./ReferenceListPanel.vue";

defineProps({
  analyzingRefId: { type: [String, Number], default: null },
  hasMore: { type: Boolean, default: false },
  isDeepAnalyzed: { type: Function, required: true },
  listLoading: { type: Boolean, default: false },
  loading: { type: Boolean, default: false },
  references: { type: Array, default: () => [] },
  totalCount: { type: Number, default: 0 },
});

defineEmits([
  "scroll-near-end",
  "preview-reference",
  "deep-analyze",
  "edit-tags",
  "delete-reference",
]);
</script>

<style scoped>
.loading-container {
  display: flex;
  justify-content: center;
  padding: 60px;
}
</style>
