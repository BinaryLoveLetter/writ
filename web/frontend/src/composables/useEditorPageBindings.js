import { computed } from "vue";

export function useEditorPageBindings(context) {
  const frameProps = computed(() => ({
    contentLength: context.content.value.length,
    currentChapter: context.currentChapter.value,
    mobileTab: context.mobileTab.value,
    saveIndicatorStatus: context.saveIndicatorStatus.value,
    saveError: context.saveError.value,
    saveMessage: context.saveMessage.value,
    saveWarning: context.saveWarning.value,
  }));

  const frameEvents = {
    back: context.goBack,
    "open-ai": () => {
      context.mobileTab.value = "ai";
      context.showAIPanel.value = true;
    },
    save: context.saveContent,
    "toggle-ai": () => {
      context.showAIPanel.value = !context.showAIPanel.value;
    },
    "update:mobile-tab": (value) => {
      context.mobileTab.value = value;
    },
  };

  const workspaceProps = computed(() => ({
    aiDetectResult: context.aiDetectResult.value,
    aiLoading: context.aiLoading.value,
    aiLoadingText: context.aiLoadingText.value,
    aiResult: context.aiResult.value,
    aiResultSource: context.aiResultSource.value,
    aiResultStale: context.aiResultStale.value,
    aiApplying: context.aiApplying.value,
    saveError: context.saveError.value,
    saveMessage: context.saveMessage.value,
    saveWarning: context.saveWarning.value,
    aiRewriteResult: context.aiRewriteResult.value,
    aiRewriting: context.aiRewriting.value,
    aiTab: context.aiTab.value,
    antiSlopResult: context.antiSlopResult.value,
    availableRefs: context.availableRefs.value,
    branchChoices: context.branchChoices.value,
    branchLoading: context.branchLoading.value,
    branchStatus: context.branchStatus.value,
    chapterList: context.chapterList.value,
    chapterTitle: context.chapterTitle.value,
    checklistReport: context.checklistReport.value,
    content: context.content.value,
    contextLabels: context.contextLabels,
    contextLoading: context.contextLoading.value,
    contextPreview: context.contextPreview.value,
    costReport: context.costReport.value,
    currentChapter: context.currentChapter.value,
    currentChapterId: context.currentChapterId.value,
    directorInput: context.directorInput.value,
    directorResult: context.directorResult.value,
    directorType: context.directorType.value,
    dragIndex: context.dragIndex.value,
    dragOverIndex: context.dragOverIndex.value,
    expandedSections: context.expandedSections.value,
    foreshadowLoading: context.foreshadowLoading.value,
    foreshadows: context.foreshadows.value,
    isSpeaking: context.isSpeaking.value,
    mobileTab: context.mobileTab.value,
    moodImageUrl: context.moodImageUrl.value,
    outlineText: context.outlineText.value,
    paragraphs: context.paragraphs.value,
    publishLoading: context.publishLoading.value,
    publishResult: context.publishResult.value,
    qualityLoading: context.qualityLoading.value,
    qualityReport: context.qualityReport.value,
    readerLoading: context.readerLoading.value,
    readerResult: context.readerResult.value,
    refLoading: context.refLoading.value,
    refLoadError: context.refLoadError.value,
    referenceMode: context.referenceMode.value,
    referenceDirty: context.referenceDirty.value,
    referenceSaving: context.referenceSaving.value,
    referenceSaveError: context.referenceSaveError.value,
    ruleAuditResult: context.ruleAuditResult.value,
    selectedRefIds: context.selectedRefIds.value,
    showAIPanel: context.showAIPanel.value,
    showOutlineInput: context.showOutlineInput.value,
    showRefSelector: context.showRefSelector.value,
    streamProgress: context.streamProgress.value,
    tkgConflicts: context.tkgConflicts.value,
    tkgLoading: context.tkgLoading.value,
    tkgStats: context.tkgStats.value,
    writingChecklist: context.writingChecklist.value,
  }));

  const workspaceEvents = {
    "ai-detect-chapter": context.aiDetectChapter,
    "ai-rewrite-chapter": context.aiRewriteChapter,
    "anti-slop-check": context.antiSlopCheck,
    "apply-ai-result": context.applyAIResult,
    "apply-choice": context.applyChoice,
    "check-checklist": context.checkChecklist,
    "check-consistency": context.checkConsistency,
    "close-mood-image": () => {
      context.moodImageUrl.value = "";
    },
    "continue-stream": context.aiContinueStream,
    "create-chapter": context.createNewChapter,
    "director-expand": context.directorExpand,
    "drag-end": context.onDragEnd,
    "drag-leave": context.onDragLeave,
    "drag-over": context.onDragOver,
    "drag-start": context.onDragStart,
    drop: context.onDrop,
    "editor-keydown": context.handleEditorKeydown,
    "expand-selection": context.expandSelection,
    "export-epub": context.exportEpub,
    "export-pdf": context.exportPdf,
    "extract-tkg": context.extractTKG,
    "generate-audiobook-script": context.generateAudiobookScript,
    "generate-chapter": context.generateChapter,
    "generate-checklist": context.generateChecklist,
    "generate-choices": context.generateChoices,
    "generate-cover-prompt": context.generateCoverPrompt,
    "generate-mood-image": context.generateMoodImage,
    "insert-director-result": context.insertDirectorResult,
    "load-branch-status": context.loadBranchStatus,
    "load-context-preview": context.loadContextPreview,
    "load-cost-report": context.loadCostReport,
    "load-foreshadows": context.loadForeshadows,
    "load-quality-report": context.loadQualityReport,
    "recheck-quality": context.qualityRecheck,
    "request-revision": context.requestRevisionFromQuality,
    "load-reader-sim": context.loadReaderSim,
    "load-tkg-data": context.loadTKGData,
    "refresh-tkg": context.loadTKGData,
    "replace-ai-result": context.replaceWithAIResult,
    "rule-audit-check": context.ruleAuditCheck,
    "self-check-chapter": context.selfCheckChapter,
    "summarize-text": context.summarizeText,
    "suggest-continuation": context.suggestContinuation,
    "switch-chapter": context.switchChapter,
    "toggle-context-section": context.toggleContextSection,
    "toggle-ref": context.toggleRef,
    "update:reference-mode": context.updateReferenceMode,
    "save-reference-settings": context.saveReferenceSettings,
    "reload-references": context.loadAvailableRefs,
    "toggle-ref-selector": () => {
      context.showRefSelector.value = !context.showRefSelector.value;
    },
    "toggle-speech": context.toggleSpeech,
    "update:ai-tab": (value) => {
      context.aiTab.value = value;
    },
    "update:chapter-title": (value) => {
      context.chapterTitle.value = value;
    },
    "update:content": (value) => {
      context.content.value = value;
    },
    "update:director-input": (value) => {
      context.directorInput.value = value;
    },
    "update:director-type": (value) => {
      context.directorType.value = value;
    },
    "update:outline-text": (value) => {
      context.outlineText.value = value;
    },
  };

  return {
    frameEvents,
    frameProps,
    workspaceEvents,
    workspaceProps,
  };
}
