import { computed, watchEffect } from "vue";

export function useReferencePageBindings(context) {
  watchEffect(() => {
    context.previewModalRef.value = context.pageShellRef.value;
  });

  const libraryProps = computed(() => ({
    analyzingRefId: context.analyzingRefId.value,
    buildingIndex: context.buildingIndex.value,
    classifying: context.classifying.value,
    genreOptions: context.genreOptions.value,
    hasMore: context.referenceStore.hasMore,
    importing: context.importing.value,
    isDeepAnalyzed: context.isDeepAnalyzed,
    listLoading: context.referenceStore.loading,
    loading: context.loading.value,
    references: context.references.value,
    refStats: context.refStats.value,
    scanningDupes: context.scanningDupes.value,
    scanningWatch: context.scanningWatch.value,
    searchQuery: context.searchQuery.value,
    selectedGenre: context.selectedGenre.value,
    semanticSearching: context.semanticSearching.value,
    showDiagnostics: context.showDiagnostics.value,
    storageStats: context.storageStats.value,
    totalCount: context.referenceStore.totalCount,
    vectorIndexStats: context.vectorIndexStats.value,
    watchFolderPath: context.watchFolderPath.value,
    watchResult: context.watchResult.value,
  }));

  const libraryEvents = {
    "add-reference": () => {
      context.showAddDialog.value = true;
    },
    "batch-classify": context.batchClassify,
    "build-vector-index": context.buildVectorIndex,
    "close-watch-result": () => {
      context.watchResult.value = null;
    },
    "deep-analyze": context.deepAnalyze,
    "delete-reference": context.deleteReference,
    "edit-tags": context.editTags,
    "file-upload": context.handleFileUpload,
    import: () => {
      context.showImportDialog.value = true;
    },
    "load-popular": context.loadPopular,
    "load-vector-index-stats": context.loadVectorIndexStats,
    "open-storage": () => {
      context.showStorageDialog.value = true;
    },
    "preview-reference": context.previewReference,
    "scan-duplicates": context.scanDuplicates,
    "scan-watch-folder": context.scanWatchFolder,
    "scroll-near-end": context.onScroll,
    "semantic-search": context.semanticSearch,
    "toggle-diagnostics": () => {
      context.showDiagnostics.value = !context.showDiagnostics.value;
    },
    "update:search-query": (value) => {
      context.searchQuery.value = value;
      context.handleSearch();
    },
    "update:selected-genre": (value) => {
      context.selectedGenre.value = value;
      context.filterByGenre();
    },
    upload: context.triggerFileUpload,
  };

  const dialogProps = computed(() => ({
    applyingPolicy: context.applyingPolicy.value,
    chapterList: context.chapterList.value,
    chapterLoading: context.chapterLoading.value,
    currentChapterIndex: context.currentChapterIndex.value,
    currentChapterTitle: context.currentChapterTitle.value,
    directoryAutoAnalyze: context.directoryAutoAnalyze.value,
    directoryImporting: context.directoryImporting.value,
    directoryMaxFiles: context.directoryMaxFiles.value,
    directoryPath: context.directoryPath.value,
    directoryRecursive: context.directoryRecursive.value,
    directoryResult: context.directoryResult.value,
    dupeGroups: context.dupeGroups.value,
    dupeSelectedIds: context.dupeSelectedIds.value,
    dupeStats: context.dupeStats.value,
    hasNextChapter: context.hasNextChapter.value,
    importTab: context.importTab.value,
    jsonImportData: context.jsonImportData.value,
    linksAutoAnalyze: context.linksAutoAnalyze.value,
    linksImporting: context.linksImporting.value,
    linksResult: context.linksResult.value,
    linkUrls: context.linkUrls.value,
    migrateResult: context.migrateResult.value,
    migrating: context.migrating.value,
    newRef: context.newRef.value,
    policyResult: context.policyResult.value,
    previewLoading: context.previewLoading.value,
    previewLoadingMore: context.previewLoadingMore.value,
    previewOffset: context.previewOffset.value,
    previewRef: context.previewRef.value,
    previewText: context.previewText.value,
    previewTotalLength: context.previewTotalLength.value,
    showAddDialog: context.showAddDialog.value,
    showChapterList: context.showChapterList.value,
    showDupeDialog: context.showDupeDialog.value,
    showImportDialog: context.showImportDialog.value,
    showPreviewDialog: context.showPreviewDialog.value,
    showStorageDialog: context.showStorageDialog.value,
    showTagDialog: context.showTagDialog.value,
    singleUploadResult: context.singleUploadResult.value,
    storageStats: context.storageStats.value,
    tagEditField: context.tagEditField.value,
    tagEditRef: context.tagEditRef.value,
    tagEditValue: context.tagEditValue.value,
    uploadResults: context.uploadResults.value,
  }));

  const dialogEvents = {
    "add-reference": context.addReference,
    "apply-storage-policy": context.applyStoragePolicy,
    "batch-drop": context.handleDrop,
    "batch-import-json": context.batchImportJson,
    "batch-upload": context.handleBatchUpload,
    "close-add": () => {
      context.showAddDialog.value = false;
    },
    "close-dupe": () => {
      context.showDupeDialog.value = false;
    },
    "close-import": () => {
      context.showImportDialog.value = false;
    },
    "close-preview": () => {
      context.showPreviewDialog.value = false;
    },
    "close-storage": () => {
      context.showStorageDialog.value = false;
    },
    "close-tag": () => {
      context.showTagDialog.value = false;
    },
    "import-directory": context.importDirectory,
    "import-links": context.importLinks,
    "jump-to-chapter": context.jumpToChapter,
    "migrate-to-files": context.migrateToFiles,
    "next-chapter": context.nextChapter,
    "previous-chapter": context.prevChapter,
    "reader-scroll": context.onReaderScroll,
    "remove-selected-dupes": context.removeSelectedDupes,
    "save-tags": context.saveTags,
    "single-drop": context.handleSingleDrop,
    "single-upload": context.handleSingleUpload,
    "toggle-chapter-list": () => {
      context.showChapterList.value = !context.showChapterList.value;
    },
    "toggle-dupe-selection": context.toggleDupeSelection,
    "update-new-reference-field": context.updateNewReferenceField,
    "update:directory-auto-analyze": (value) => {
      context.directoryAutoAnalyze.value = value;
    },
    "update:directory-max-files": (value) => {
      context.directoryMaxFiles.value = value;
    },
    "update:directory-path": (value) => {
      context.directoryPath.value = value;
    },
    "update:directory-recursive": (value) => {
      context.directoryRecursive.value = value;
    },
    "update:import-tab": (value) => {
      context.importTab.value = value;
    },
    "update:json-import-data": (value) => {
      context.jsonImportData.value = value;
    },
    "update:link-urls": (value) => {
      context.linkUrls.value = value;
    },
    "update:links-auto-analyze": (value) => {
      context.linksAutoAnalyze.value = value;
    },
    "update:tag-edit-value": (value) => {
      context.tagEditValue.value = value;
    },
  };

  return {
    dialogEvents,
    dialogProps,
    libraryEvents,
    libraryProps,
  };
}
