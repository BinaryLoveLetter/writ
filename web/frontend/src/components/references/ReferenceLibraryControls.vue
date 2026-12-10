<template>
  <VectorDiagnosticsPanel
    v-if="showDiagnostics"
    @build-index="$emit('build-vector-index')"
  />

  <ReferenceSearchPanel
    :search-query="searchQuery"
    :semantic-searching="semanticSearching"
    :building-index="buildingIndex"
    :vector-index-stats="vectorIndexStats"
    :show-diagnostics="showDiagnostics"
    @update:search-query="$emit('update:search-query', $event)"
    @semantic-search="$emit('semantic-search')"
    @build-vector-index="$emit('build-vector-index')"
    @load-vector-index-stats="$emit('load-vector-index-stats')"
    @toggle-diagnostics="$emit('toggle-diagnostics')"
  />

  <ReferenceActionBar
    ref="actionBarRef"
    :classifying="classifying"
    :scanning-dupes="scanningDupes"
    :scanning-watch="scanningWatch"
    :genre-options="genreOptions"
    :selected-genre="selectedGenre"
    :importing="importing"
    @load-popular="$emit('load-popular')"
    @add-reference="$emit('add-reference')"
    @import="$emit('import')"
    @upload="$emit('upload')"
    @batch-classify="$emit('batch-classify')"
    @scan-duplicates="$emit('scan-duplicates')"
    @scan-watch-folder="$emit('scan-watch-folder')"
    @open-storage="$emit('open-storage')"
    @update:selected-genre="$emit('update:selected-genre', $event)"
    @file-upload="$emit('file-upload', $event)"
  />

  <WatchFolderResultCard
    :watch-result="watchResult"
    :scanning-watch="scanningWatch"
    @close="$emit('close-watch-result')"
    @scan-watch-folder="$emit('scan-watch-folder')"
  />
</template>

<script setup>
import { ref } from "vue";
import ReferenceActionBar from "./ReferenceActionBar.vue";
import ReferenceSearchPanel from "./ReferenceSearchPanel.vue";
import VectorDiagnosticsPanel from "../VectorDiagnosticsPanel.vue";
import WatchFolderResultCard from "./WatchFolderResultCard.vue";

defineProps({
  buildingIndex: { type: Boolean, default: false },
  classifying: { type: Boolean, default: false },
  genreOptions: { type: Array, default: () => [] },
  importing: { type: Boolean, default: false },
  scanningDupes: { type: Boolean, default: false },
  scanningWatch: { type: Boolean, default: false },
  searchQuery: { type: String, default: "" },
  selectedGenre: { type: String, default: "" },
  semanticSearching: { type: Boolean, default: false },
  showDiagnostics: { type: Boolean, default: false },
  vectorIndexStats: { type: Object, default: null },
  watchResult: { type: Object, default: null },
});

defineEmits([
  "add-reference",
  "batch-classify",
  "build-vector-index",
  "close-watch-result",
  "file-upload",
  "import",
  "load-popular",
  "load-vector-index-stats",
  "open-storage",
  "scan-duplicates",
  "scan-watch-folder",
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
