import { computed, onMounted, onUnmounted, ref } from "vue";
import { useRoute } from "vue-router";
import { useReferenceStore } from "../stores/reference";
import { useConfirm } from "./useConfirm";
import { useReferenceCrudAndTags } from "./useReferenceCrudAndTags";
import { useReferenceImport } from "./useReferenceImport";
import { useReferenceMaintenance } from "./useReferenceMaintenance";
import { useReferencePageBindings } from "./useReferencePageBindings";
import { useReferencePreview } from "./useReferencePreview";
import { useReferenceSearchAndStats } from "./useReferenceSearchAndStats";

export function useReferencesPage() {
  const referenceStore = useReferenceStore();
  const route = useRoute();
  const { confirm } = useConfirm();

  const references = computed(() => referenceStore.references);
  const loading = computed(() => referenceStore.loading);
  const showAddDialog = ref(false);
  const showImportDialog = ref(false);
  const showPreviewDialog = ref(false);
  const pageShellRef = ref(null);

  const {
    previewRef,
    previewText,
    previewLoading,
    previewLoadingMore,
    previewOffset,
    previewTotalLength,
    previewModalRef,
    showChapterList,
    chapterList,
    chapterLoading,
    currentChapterIndex,
    currentChapterTitle,
    hasNextChapter,
    previewReference,
    jumpToChapter,
    prevChapter,
    nextChapter,
    onReaderScroll,
  } = useReferencePreview();

  const {
    analyzingRefId,
    showTagDialog,
    tagEditRef,
    tagEditField,
    tagEditValue,
    newRef,
    updateNewReferenceField,
    addReference,
    deleteReference,
    isDeepAnalyzed,
    deepAnalyze,
    editTags,
    saveTags,
  } = useReferenceCrudAndTags(referenceStore, {
    confirm,
    closeAddDialog: () => {
      showAddDialog.value = false;
    },
  });

  const {
    searchQuery,
    refStats,
    storageStats,
    watchFolderPath,
    semanticSearching,
    genreOptions,
    selectedGenre,
    buildingIndex,
    vectorIndexStats,
    showDiagnostics,
    handleSearch,
    loadPopular,
    loadRefStats,
    loadStorageStats,
    loadWatchFolderPath,
    loadGenreTaxonomy,
    semanticSearch,
    filterByGenre,
    buildVectorIndex,
    loadVectorIndexStats,
    clearSearchTimer,
  } = useReferenceSearchAndStats(referenceStore);

  const {
    importing,
    importTab,
    jsonImportData,
    uploadResults,
    singleUploadResult,
    directoryPath,
    directoryRecursive,
    directoryAutoAnalyze,
    directoryMaxFiles,
    directoryImporting,
    directoryResult,
    linkUrls,
    linksAutoAnalyze,
    linksImporting,
    linksResult,
    batchImportJson,
    triggerFileUpload,
    handleFileUpload,
    handleBatchUpload,
    handleDrop,
    handleSingleUpload,
    handleSingleDrop,
    importDirectory,
    importLinks,
  } = useReferenceImport({
    actionBarRef: pageShellRef,
    onReferencesChanged: loadReferences,
    onStatsChanged: loadRefStats,
    closeImportDialog: () => {
      showImportDialog.value = false;
    },
  });

  const {
    classifying,
    scanningDupes,
    scanningWatch,
    watchResult,
    showDupeDialog,
    dupeGroups,
    dupeStats,
    dupeSelectedIds,
    showStorageDialog,
    migrating,
    migrateResult,
    applyingPolicy,
    policyResult,
    scanWatchFolder,
    scanDuplicates,
    toggleDupeSelection,
    removeSelectedDupes,
    batchClassify,
    migrateToFiles,
    applyStoragePolicy,
  } = useReferenceMaintenance({
    confirm,
    onReferencesChanged: loadReferences,
    onGenresChanged: loadGenreTaxonomy,
    onStorageStatsChanged: loadStorageStats,
  });

  const { dialogEvents, dialogProps, libraryEvents, libraryProps } =
    useReferencePageBindings({
      addReference,
      analyzingRefId,
      applyingPolicy,
      batchClassify,
      batchImportJson,
      buildVectorIndex,
      buildingIndex,
      chapterList,
      chapterLoading,
      classifying,
      currentChapterIndex,
      currentChapterTitle,
      deepAnalyze,
      deleteReference,
      directoryAutoAnalyze,
      directoryImporting,
      directoryMaxFiles,
      directoryPath,
      directoryRecursive,
      directoryResult,
      dupeGroups,
      dupeSelectedIds,
      dupeStats,
      editTags,
      filterByGenre,
      genreOptions,
      handleBatchUpload,
      handleDrop,
      handleFileUpload,
      handleSearch,
      handleSingleDrop,
      handleSingleUpload,
      hasNextChapter,
      importDirectory,
      importLinks,
      importing,
      importTab,
      isDeepAnalyzed,
      jsonImportData,
      jumpToChapter,
      linkUrls,
      linksAutoAnalyze,
      linksImporting,
      linksResult,
      loadPopular,
      loadVectorIndexStats,
      loading,
      migrateResult,
      migrateToFiles,
      migrating,
      newRef,
      nextChapter,
      onReaderScroll,
      onScroll,
      pageShellRef,
      policyResult,
      prevChapter,
      previewLoading,
      previewLoadingMore,
      previewModalRef,
      previewOffset,
      previewRef,
      previewReference,
      previewText,
      previewTotalLength,
      referenceStore,
      references,
      refStats,
      removeSelectedDupes,
      saveTags,
      scanDuplicates,
      scanningDupes,
      scanningWatch,
      scanWatchFolder,
      searchQuery,
      selectedGenre,
      semanticSearch,
      semanticSearching,
      showAddDialog,
      showChapterList,
      showDiagnostics,
      showDupeDialog,
      showImportDialog,
      showPreviewDialog,
      showStorageDialog,
      showTagDialog,
      singleUploadResult,
      storageStats,
      tagEditField,
      tagEditRef,
      tagEditValue,
      toggleDupeSelection,
      triggerFileUpload,
      updateNewReferenceField,
      uploadResults,
      vectorIndexStats,
      watchFolderPath,
      watchResult,
      applyStoragePolicy,
    });

  onMounted(() => {
    referenceStore.fetchReferences();
    loadRefStats();
    loadStorageStats();
    loadWatchFolderPath();
    loadGenreTaxonomy();
    loadVectorIndexStats();

    if (route.query.open === "diagnostics") {
      showDiagnostics.value = true;
    }
  });

  onUnmounted(() => {
    clearSearchTimer();
  });

  async function loadReferences() {
    await referenceStore.fetchReferences();
  }

  function onScroll(el) {
    if (!el || referenceStore.loading || !referenceStore.hasMore) return;
    const threshold = 100;
    if (el.scrollHeight - el.scrollTop - el.clientHeight < threshold) {
      referenceStore.loadMore();
    }
  }

  return {
    dialogEvents,
    dialogProps,
    libraryEvents,
    libraryProps,
    pageShellRef,
  };
}
