<template>
  <AddReferenceModal
    :show="showAddDialog"
    :reference="newRef"
    @add-reference="$emit('add-reference')"
    @close="$emit('close-add')"
    @update-field="$emit('update-new-reference-field', $event)"
  />

  <ReferenceImportModal
    :show="showImportDialog"
    :import-tab="importTab"
    :json-import-data="jsonImportData"
    :upload-results="uploadResults"
    :single-upload-result="singleUploadResult"
    :directory-path="directoryPath"
    :directory-recursive="directoryRecursive"
    :directory-auto-analyze="directoryAutoAnalyze"
    :directory-max-files="directoryMaxFiles"
    :directory-importing="directoryImporting"
    :directory-result="directoryResult"
    :link-urls="linkUrls"
    :links-auto-analyze="linksAutoAnalyze"
    :links-importing="linksImporting"
    :links-result="linksResult"
    @batch-drop="$emit('batch-drop', $event)"
    @batch-import-json="$emit('batch-import-json')"
    @batch-upload="$emit('batch-upload', $event)"
    @close="$emit('close-import')"
    @import-directory="$emit('import-directory')"
    @import-links="$emit('import-links')"
    @single-drop="$emit('single-drop', $event)"
    @single-upload="$emit('single-upload', $event)"
    @update:directory-auto-analyze="
      $emit('update:directory-auto-analyze', $event)
    "
    @update:directory-max-files="$emit('update:directory-max-files', $event)"
    @update:directory-path="$emit('update:directory-path', $event)"
    @update:directory-recursive="$emit('update:directory-recursive', $event)"
    @update:import-tab="$emit('update:import-tab', $event)"
    @update:json-import-data="$emit('update:json-import-data', $event)"
    @update:link-urls="$emit('update:link-urls', $event)"
    @update:links-auto-analyze="$emit('update:links-auto-analyze', $event)"
  />

  <ReferencePreviewModal
    ref="previewModalInnerRef"
    :show="showPreviewDialog"
    :reference="previewRef"
    :show-chapter-list="showChapterList"
    :chapter-list="chapterList"
    :chapter-loading="chapterLoading"
    :current-chapter-index="currentChapterIndex"
    :current-chapter-title="currentChapterTitle"
    :preview-loading="previewLoading"
    :preview-text="previewText"
    :preview-loading-more="previewLoadingMore"
    :preview-offset="previewOffset"
    :preview-total-length="previewTotalLength"
    :has-next-chapter="hasNextChapter"
    @close="$emit('close-preview')"
    @jump-to-chapter="$emit('jump-to-chapter', $event)"
    @next-chapter="$emit('next-chapter')"
    @previous-chapter="$emit('previous-chapter')"
    @reader-scroll="$emit('reader-scroll', $event)"
    @toggle-chapter-list="$emit('toggle-chapter-list')"
  />

  <DuplicateScanModal
    :show="showDupeDialog"
    :dupe-stats="dupeStats"
    :dupe-groups="dupeGroups"
    :selected-ids="dupeSelectedIds"
    @close="$emit('close-dupe')"
    @remove-selected="$emit('remove-selected-dupes')"
    @toggle-selection="$emit('toggle-dupe-selection', $event)"
  />

  <ReferenceTagDialog
    :show="showTagDialog"
    :reference-title="tagEditRef?.title || ''"
    :field="tagEditField"
    :value="tagEditValue"
    @close="$emit('close-tag')"
    @save="$emit('save-tags')"
    @update:value="$emit('update:tag-edit-value', $event)"
  />

  <StorageManagementModal
    :show="showStorageDialog"
    :storage-stats="storageStats"
    :migrating="migrating"
    :migrate-result="migrateResult"
    :applying-policy="applyingPolicy"
    :policy-result="policyResult"
    @apply-storage-policy="$emit('apply-storage-policy')"
    @close="$emit('close-storage')"
    @migrate-to-files="$emit('migrate-to-files')"
  />
</template>

<script setup>
import { ref } from "vue";
import AddReferenceModal from "./AddReferenceModal.vue";
import DuplicateScanModal from "./DuplicateScanModal.vue";
import ReferenceImportModal from "./ReferenceImportModal.vue";
import ReferencePreviewModal from "./ReferencePreviewModal.vue";
import ReferenceTagDialog from "./ReferenceTagDialog.vue";
import StorageManagementModal from "./StorageManagementModal.vue";

defineProps({
  applyingPolicy: { type: Boolean, default: false },
  chapterList: { type: Array, default: () => [] },
  chapterLoading: { type: Boolean, default: false },
  currentChapterIndex: { type: Number, default: -1 },
  currentChapterTitle: { type: String, default: "" },
  directoryAutoAnalyze: { type: Boolean, default: true },
  directoryImporting: { type: Boolean, default: false },
  directoryMaxFiles: { type: Number, default: 200 },
  directoryPath: { type: String, default: "" },
  directoryRecursive: { type: Boolean, default: true },
  directoryResult: { type: Object, default: null },
  dupeGroups: { type: Array, default: () => [] },
  dupeSelectedIds: { type: Array, default: () => [] },
  dupeStats: { type: Object, default: null },
  hasNextChapter: { type: Boolean, default: false },
  importTab: { type: String, default: "json" },
  jsonImportData: { type: String, default: "" },
  linksAutoAnalyze: { type: Boolean, default: true },
  linksImporting: { type: Boolean, default: false },
  linksResult: { type: Object, default: null },
  linkUrls: { type: String, default: "" },
  migrateResult: { type: Object, default: null },
  migrating: { type: Boolean, default: false },
  newRef: { type: Object, required: true },
  policyResult: { type: Object, default: null },
  previewLoading: { type: Boolean, default: false },
  previewLoadingMore: { type: Boolean, default: false },
  previewOffset: { type: Number, default: 0 },
  previewRef: { type: Object, default: null },
  previewText: { type: String, default: "" },
  previewTotalLength: { type: Number, default: 0 },
  showAddDialog: { type: Boolean, default: false },
  showChapterList: { type: Boolean, default: false },
  showDupeDialog: { type: Boolean, default: false },
  showImportDialog: { type: Boolean, default: false },
  showPreviewDialog: { type: Boolean, default: false },
  showStorageDialog: { type: Boolean, default: false },
  showTagDialog: { type: Boolean, default: false },
  singleUploadResult: { type: Object, default: null },
  storageStats: { type: Object, default: null },
  tagEditField: { type: String, default: "" },
  tagEditRef: { type: Object, default: null },
  tagEditValue: { type: String, default: "" },
  uploadResults: { type: Array, default: () => [] },
});

defineEmits([
  "add-reference",
  "apply-storage-policy",
  "batch-drop",
  "batch-import-json",
  "batch-upload",
  "close-add",
  "close-dupe",
  "close-import",
  "close-preview",
  "close-storage",
  "close-tag",
  "import-directory",
  "import-links",
  "jump-to-chapter",
  "migrate-to-files",
  "next-chapter",
  "previous-chapter",
  "reader-scroll",
  "remove-selected-dupes",
  "save-tags",
  "single-drop",
  "single-upload",
  "toggle-chapter-list",
  "toggle-dupe-selection",
  "update-new-reference-field",
  "update:directory-auto-analyze",
  "update:directory-max-files",
  "update:directory-path",
  "update:directory-recursive",
  "update:import-tab",
  "update:json-import-data",
  "update:link-urls",
  "update:links-auto-analyze",
  "update:tag-edit-value",
]);

const previewModalInnerRef = ref(null);

function scrollContentToTop() {
  previewModalInnerRef.value?.scrollContentToTop?.();
}

defineExpose({
  scrollContentToTop,
});
</script>
