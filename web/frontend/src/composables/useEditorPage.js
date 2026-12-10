import { computed, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { useChapterStore } from "../stores/chapter";
import { useNovelStore } from "../stores/novel";
import { usePresetStore } from "../stores/preset";
import { EDITOR_CONTEXT_LABELS } from "../constants/editorContextLabels";
import { useConfirm } from "./useConfirm";
import { useEditorAiActions } from "./useEditorAiActions";
import { useEditorChapterOrder } from "./useEditorChapterOrder";
import { useEditorChapterSession } from "./useEditorChapterSession";
import { useEditorContextTools } from "./useEditorContextTools";
import { useEditorCostReport } from "./useEditorCostReport";
import { useEditorInputShortcuts } from "./useEditorInputShortcuts";
import { useEditorLifecycle } from "./useEditorLifecycle";
import { useEditorNarrativeTools } from "./useEditorNarrativeTools";
import { useEditorPageBindings } from "./useEditorPageBindings";
import { useEditorPublishing } from "./useEditorPublishing";
import { useEditorQualityTools } from "./useEditorQualityTools";
import { useEditorReaderTools } from "./useEditorReaderTools";
import { useEditorReferences } from "./useEditorReferences";
import { useEditorStreaming } from "./useEditorStreaming";

export function useEditorPage() {
  const route = useRoute();
  const router = useRouter();
  const chapterStore = useChapterStore();
  const novelStore = useNovelStore();
  const presetStore = usePresetStore();
  const { confirm } = useConfirm();

  const content = ref("");
  const chapterTitle = ref("");
  const showAIPanel = ref(false);
  const aiTab = ref("actions");
  const aiResult = ref("");
  const aiResultMeta = ref(null);
  const aiLoading = ref(false);
  const aiLoadingText = ref("AI思考中...");
  const streamProgress = ref(0);
  const showOutlineInput = ref(true);
  const outlineText = ref("");
  const directorInput = ref("");
  const directorType = ref("");
  const directorResult = ref(null);
  const contextLabels = EDITOR_CONTEXT_LABELS;
  const mobileTab = ref("editor");

  const editorReferences = useEditorReferences(novelStore);
  const {
    selectedRefIds,
    referenceMode,
    saveReferenceSettings,
    loadAvailableRefs,
  } = editorReferences;
  const editorSession = useEditorChapterSession({
    route,
    router,
    chapterStore,
    novelStore,
    confirm,
    content,
    chapterTitle,
    outlineText,
    resetAIPanelState,
    loadAvailableRefs,
  });
  const {
    novelId,
    currentChapterId,
    currentChapter,
    chapterList,
    saveStatus,
    loadEditorData,
    saveContent,
    scheduleAutoSave,
    clearAutoSaveTimer,
    editorContext,
  } = editorSession;
  const saveIndicatorStatus = computed(() => {
    if (saveStatus.value === "unsaved") return "unsaved";
    return saveStatus.value;
  });
  const chapterOrder = useEditorChapterOrder(chapterList);
  const editorPublishing = useEditorPublishing(novelId);
  const qualityTools = useEditorQualityTools({
    novelId,
    currentChapterId,
    currentChapter,
    chapterTitle,
    content,
    aiResult,
    aiResultMeta,
    aiLoading,
    aiTab,
    editorContext,
  });
  const { antiSlopResult, ruleAuditResult, aiDetectResult, aiRewriteResult } =
    qualityTools;
  const readerTools = useEditorReaderTools({
    novelId,
    currentChapter,
    content,
  });
  const { readerResult, writingChecklist, checklistReport } = readerTools;
  const { costReport, loadCostReport } = useEditorCostReport();
  const costTools = { costReport, loadCostReport };
  const narrativeTools = useEditorNarrativeTools({
    novelId,
    currentChapter,
  });
  const { foreshadows, branchChoices, tkgStats, tkgConflicts } = narrativeTools;
  const contextTools = useEditorContextTools({
    novelId,
    currentChapter,
  });
  const { contextPreview, expandedSections, qualityReport } = contextTools;
  const aiActions = useEditorAiActions({
    novelId,
    currentChapterId,
    currentChapter,
    chapterTitle,
    chapterList,
    content,
    outlineText,
    selectedRefIds,
    referenceMode,
    saveReferenceSettings,
    aiResult,
    aiResultMeta,
    aiLoading,
    qualityReport,
    directorInput,
    directorType,
    directorResult,
    novelStore,
    presetStore,
    confirm,
    saveContent,
    editorContext,
  });
  const { suggestContinuation } = aiActions;
  const streaming = useEditorStreaming({
    novelId,
    content,
    outlineText,
    aiResult,
    aiResultMeta,
    currentChapterId,
    currentChapter,
    chapterTitle,
    editorContext,
    aiLoading,
    aiLoadingText,
    streamProgress,
  });
  const { abortStream } = streaming;

  const inputShortcuts = useEditorInputShortcuts({
    content,
    saveContent,
    suggestContinuation,
  });
  const { handleWindowKeydown } = inputShortcuts;
  const { goBack } = useEditorLifecycle({
    route,
    router,
    novelId,
    content,
    chapterTitle,
    loadEditorData,
    scheduleAutoSave,
    clearAutoSaveTimer,
    handleWindowKeydown,
    abortStream,
  });

  const { frameEvents, frameProps, workspaceEvents, workspaceProps } =
    useEditorPageBindings({
      ...editorReferences,
      ...editorSession,
      ...chapterOrder,
      ...editorPublishing,
      ...qualityTools,
      ...readerTools,
      ...costTools,
      ...narrativeTools,
      ...contextTools,
      ...aiActions,
      ...streaming,
      ...inputShortcuts,
      aiLoading,
      aiLoadingText,
      aiResult,
      aiTab,
      chapterTitle,
      content,
      contextLabels,
      directorInput,
      directorResult,
      directorType,
      goBack,
      mobileTab,
      outlineText,
      saveIndicatorStatus,
      showAIPanel,
      showOutlineInput,
      streamProgress,
    });

  function resetAIPanelState() {
    aiResult.value = "";
    aiResultMeta.value = null;
    qualityReport.value = null;
    readerResult.value = null;
    antiSlopResult.value = null;
    ruleAuditResult.value = null;
    aiDetectResult.value = null;
    aiRewriteResult.value = null;
    directorResult.value = null;
    branchChoices.value = [];
    writingChecklist.value = [];
    checklistReport.value = null;
    foreshadows.value = [];
    tkgStats.value = null;
    tkgConflicts.value = [];
    contextPreview.value = null;
    expandedSections.value = {};
  }

  return {
    frameEvents,
    frameProps,
    workspaceEvents,
    workspaceProps,
  };
}
