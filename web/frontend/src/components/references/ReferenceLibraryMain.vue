<template>
  <h2 class="title-gothic">📖 参考数据库</h2>

  <ReferenceStatsBar
    :ref-stats="refStats"
    :storage-stats="storageStats"
    :watch-folder-path="watchFolderPath"
  />

  <ReferenceLibraryControls
    ref="actionBarRef"
    :search-query="searchQuery"
    :semantic-searching="semanticSearching"
    :building-index="buildingIndex"
    :vector-index-stats="vectorIndexStats"
    :show-diagnostics="showDiagnostics"
    :classifying="classifying"
    :scanning-dupes="scanningDupes"
    :scanning-watch="scanningWatch"
    :genre-options="genreOptions"
    :selected-genre="selectedGenre"
    :importing="importing"
    :watch-result="watchResult"
    @load-popular="$emit('load-popular')"
    @add-reference="$emit('add-reference')"
    @import="$emit('import')"
    @upload="$emit('upload')"
    @batch-classify="$emit('batch-classify')"
    @scan-duplicates="$emit('scan-duplicates')"
    @scan-watch-folder="$emit('scan-watch-folder')"
    @open-storage="$emit('open-storage')"
    @semantic-search="$emit('semantic-search')"
    @build-vector-index="$emit('build-vector-index')"
    @load-vector-index-stats="$emit('load-vector-index-stats')"
    @toggle-diagnostics="$emit('toggle-diagnostics')"
    @close-watch-result="$emit('close-watch-result')"
    @update:search-query="$emit('update:search-query', $event)"
    @update:selected-genre="$emit('update:selected-genre', $event)"
    @file-upload="$emit('file-upload', $event)"
  />

  <ReferenceBrowseState
    :references="references"
    :loading="loading"
    :list-loading="listLoading"
    :has-more="hasMore"
    :total-count="totalCount"
    :analyzing-ref-id="analyzingRefId"
    :is-deep-analyzed="isDeepAnalyzed"
    @scroll-near-end="$emit('scroll-near-end', $event)"
    @preview-reference="$emit('preview-reference', $event)"
    @deep-analyze="$emit('deep-analyze', $event)"
    @edit-tags="$emit('edit-tags', $event)"
    @delete-reference="$emit('delete-reference', $event)"
  />
</template>

<script setup>
import { ref } from "vue";
import ReferenceBrowseState from "./ReferenceBrowseState.vue";
import ReferenceLibraryControls from "./ReferenceLibraryControls.vue";
import ReferenceStatsBar from "./ReferenceStatsBar.vue";

defineProps({
  analyzingRefId: { type: [Number, String], default: null },
  buildingIndex: { type: Boolean, default: false },
  classifying: { type: Boolean, default: false },
  genreOptions: { type: Array, default: () => [] },
  hasMore: { type: Boolean, default: false },
  importing: { type: Boolean, default: false },
  isDeepAnalyzed: { type: Function, required: true },
  listLoading: { type: Boolean, default: false },
  loading: { type: Boolean, default: false },
  references: { type: Array, default: () => [] },
  refStats: { type: Object, default: () => ({}) },
  scanningDupes: { type: Boolean, default: false },
  scanningWatch: { type: Boolean, default: false },
  searchQuery: { type: String, default: "" },
  selectedGenre: { type: String, default: "" },
  semanticSearching: { type: Boolean, default: false },
  showDiagnostics: { type: Boolean, default: false },
  storageStats: { type: Object, default: () => ({}) },
  totalCount: { type: Number, default: 0 },
  vectorIndexStats: { type: Object, default: null },
  watchFolderPath: { type: String, default: "" },
  watchResult: { type: Object, default: null },
});

defineEmits([
  "add-reference",
  "batch-classify",
  "build-vector-index",
  "close-watch-result",
  "deep-analyze",
  "delete-reference",
  "edit-tags",
  "file-upload",
  "import",
  "load-popular",
  "load-vector-index-stats",
  "open-storage",
  "preview-reference",
  "scan-duplicates",
  "scan-watch-folder",
  "scroll-near-end",
  "semantic-search",
  "toggle-diagnostics",
  "update:search-query",
  "update:selected-genre",
  "upload",
]);

const actionBarRef = ref(null);

defineExpose({
  get fileInput() {
    return actionBarRef.value?.fileInput;
  },
});
</script>
