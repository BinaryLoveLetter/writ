import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { useChapterInterventionActions } from "./useChapterInterventionActions";
import axios from "../utils/axios";
import { showToast } from "../utils/toast";
import {
  actionableSelfCheckItems,
  assignInterventionResponses,
  canApplyRevisionDraftResult,
  canCancelRevisionBatchResult,
  canCreateRevisionDraftFromQueue,
  canExecuteQueuePreview,
  canExecuteRevisionBatchFromQueue,
  canResumeRevisionBatchResult,
  canRetryRevisionBatchResult,
  canRollbackRevisionResult,
  chapterInterventionResponseData,
  estimatedQueueLlmCalls,
  isRevisionBatchTerminal,
  resetInterventionState,
  resetQueueExecutionState,
  restoredRevisionQueuePreview,
  revisionApplyStatusLabel,
  revisionDraftPreviewText,
  selfCheckQueueParams,
  visibleInterventionChapters,
} from "../utils/chapterInterventionView";

export function useChapterInterventions(novelId, emit) {
  const loading = ref(false);
  const queueLoading = ref(false);
  const executeLoading = ref(false);
  const draftLoading = ref(false);
  const applyLoading = ref(false);
  const rollbackLoading = ref(false);
  const batchLoading = ref(false);
  const batchControlLoading = ref(false);
  const summary = ref({});
  const chapters = ref([]);
  const selfCheckPlan = ref(null);
  const queuePreview = ref(null);
  const executionResult = ref(null);
  const revisionDraft = ref(null);
  const revisionApplyResult = ref(null);
  const rollbackResult = ref(null);
  const revisionBatchResult = ref(null);
  const batchRollbackResults = ref({});
  const interventionStateRefs = {
    batchRollbackResults,
    chapters,
    executionResult,
    queuePreview,
    revisionApplyResult,
    revisionBatchResult,
    revisionDraft,
    rollbackResult,
    selfCheckPlan,
    summary,
  };

  const visibleChapters = computed(() =>
    visibleInterventionChapters(chapters.value),
  );
  const selfCheckSummary = computed(() => selfCheckPlan.value?.summary || {});
  const selfCheckItems = computed(() =>
    actionableSelfCheckItems(selfCheckPlan.value),
  );
  const canExecuteQueue = computed(() =>
    canExecuteQueuePreview(queuePreview.value),
  );
  const canCreateRevisionDraft = computed(() =>
    canCreateRevisionDraftFromQueue(queuePreview.value),
  );
  const canExecuteRevisionBatch = computed(() =>
    canExecuteRevisionBatchFromQueue(queuePreview.value),
  );
  const canApplyRevisionDraft = computed(() =>
    canApplyRevisionDraftResult(revisionDraft.value, revisionApplyResult.value),
  );
  const canRollbackRevision = computed(() =>
    canRollbackRevisionResult(revisionApplyResult.value, rollbackResult.value),
  );
  const revisionDraftPreview = computed(() =>
    revisionDraftPreviewText(revisionDraft.value),
  );
  const revisionApplyStatusText = computed(() =>
    revisionApplyStatusLabel(revisionApplyResult.value),
  );
  const queueEstimatedLlmCalls = computed(() =>
    estimatedQueueLlmCalls(queuePreview.value),
  );

  const canCancelRevisionBatch = computed(() =>
    canCancelRevisionBatchResult(revisionBatchResult.value),
  );
  const canRetryRevisionBatch = computed(() =>
    canRetryRevisionBatchResult(revisionBatchResult.value),
  );
  const canResumeRevisionBatch = computed(() =>
    canResumeRevisionBatchResult(revisionBatchResult.value),
  );

  function openQueueItem(item) {
    if (item?.chapter_number) {
      emit("open-chapter", item.chapter_number);
    }
  }

  const {
    applyRevisionDraft,
    cancelRevisionBatch,
    createRevisionDraft,
    executeRevisionBatch,
    executeSelfCheckQueue,
    resumeRevisionBatch,
    retryRevisionBatch,
    rollbackBatchRevision,
    rollbackRevision,
    undoRevisionBatch,
    undoRevisionBatchItem,
    scheduleRevisionBatchPolling,
    stopRevisionBatchPolling,
  } = useChapterInterventionActions({
    applyLoading,
    batchControlLoading,
    batchLoading,
    batchRollbackResults,
    draftLoading,
    executeLoading,
    executionResult,
    loadInterventions,
    novelId,
    queuePreview,
    refreshInterventionData,
    revisionApplyResult,
    revisionBatchResult,
    revisionDraft,
    rollbackLoading,
    rollbackResult,
  });

  async function loadSelfCheckQueue(actionType) {
    if (!novelId.value) return;
    queueLoading.value = true;
    resetQueueExecutionState(interventionStateRefs);
    stopRevisionBatchPolling();
    try {
      const res = await axios.get(
        `/chapters/self-check-queue/${novelId.value}`,
        {
          params: selfCheckQueueParams(actionType),
        },
      );
      queuePreview.value = chapterInterventionResponseData(res.data);
    } catch {
      showToast("自检队列预览加载失败", "warning");
    } finally {
      queueLoading.value = false;
    }
  }

  async function loadInterventions() {
    if (!novelId.value) return;
    loading.value = true;
    try {
      const [interventionRes, selfCheckRes] = await Promise.all([
        axios.get(`/chapters/interventions/${novelId.value}`),
        axios.get(`/chapters/self-check-plan/${novelId.value}`),
      ]);
      assignInterventionResponses(
        interventionStateRefs,
        interventionRes,
        selfCheckRes,
      );
      restoreLatestRevisionBatch();
    } catch {
      showToast("章节干预建议加载失败", "warning");
    } finally {
      loading.value = false;
    }
  }

  async function refreshInterventionData() {
    if (!novelId.value) return;
    try {
      const [interventionRes, selfCheckRes] = await Promise.all([
        axios.get(`/chapters/interventions/${novelId.value}`),
        axios.get(`/chapters/self-check-plan/${novelId.value}`),
      ]);
      assignInterventionResponses(
        interventionStateRefs,
        interventionRes,
        selfCheckRes,
      );
      restoreLatestRevisionBatch();
    } catch {
      showToast("章节干预建议刷新失败", "warning");
    }
  }

  function restoreLatestRevisionBatch() {
    if (
      revisionBatchResult.value?.batch_id ||
      !selfCheckPlan.value?.latest_revision_batch?.batch_id
    )
      return;
    revisionBatchResult.value = selfCheckPlan.value.latest_revision_batch;
    queuePreview.value =
      queuePreview.value ||
      restoredRevisionQueuePreview(revisionBatchResult.value);
    if (!isRevisionBatchTerminal(revisionBatchResult.value?.status)) {
      batchLoading.value = true;
      scheduleRevisionBatchPolling();
    }
  }

  watch(novelId, () => {
    resetInterventionState(interventionStateRefs);
    stopRevisionBatchPolling();
    loadInterventions();
  });

  onMounted(() => {
    loadInterventions();
  });

  onBeforeUnmount(() => {
    stopRevisionBatchPolling();
  });

  return {
    loading,
    queueLoading,
    executeLoading,
    draftLoading,
    applyLoading,
    rollbackLoading,
    batchLoading,
    batchControlLoading,
    summary,
    chapters,
    selfCheckPlan,
    queuePreview,
    executionResult,
    revisionDraft,
    revisionApplyResult,
    rollbackResult,
    revisionBatchResult,
    batchRollbackResults,
    visibleChapters,
    selfCheckSummary,
    selfCheckItems,
    canExecuteQueue,
    canCreateRevisionDraft,
    canExecuteRevisionBatch,
    canApplyRevisionDraft,
    canRollbackRevision,
    revisionDraftPreview,
    revisionApplyStatusText,
    queueEstimatedLlmCalls,
    canCancelRevisionBatch,
    canRetryRevisionBatch,
    canResumeRevisionBatch,
    openQueueItem,
    loadSelfCheckQueue,
    createRevisionDraft,
    applyRevisionDraft,
    rollbackRevision,
    executeRevisionBatch,
    cancelRevisionBatch,
    retryRevisionBatch,
    resumeRevisionBatch,
    rollbackBatchRevision,
    undoRevisionBatch,
    undoRevisionBatchItem,
    executeSelfCheckQueue,
    loadInterventions,
  };
}
