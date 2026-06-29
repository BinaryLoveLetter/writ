import { computed, ref, watch } from "vue";
import axios from "../utils/axios";
import { normalizeTasksPayload } from "../utils/taskCenter";
import {
  levelLabel,
  narrativeStatusLabel,
  operationActionEvent,
  operationsHealthLevelLabel as formatOperationsHealthLevelLabel,
  operationsSummaryUrl,
  readinessStatusLabel,
  savedStatusLabel,
  semanticStatusLabel,
  workspaceResponseData,
  workspaceNextActions,
  workspaceTaskHint,
} from "../utils/productWorkspaceView";
import { showToast } from "../utils/toast";

export function useProductWorkspace(props, emit) {
  const selectedNovelId = ref("");
  const tasks = ref([]);
  const checkpoints = ref([]);
  const readiness = ref(null);
  const operationsSummary = ref(null);
  const loading = ref(false);
  const readinessLoading = ref(false);

  const selectedNovel = computed(
    () =>
      props.novels.find((novel) => novel.id === selectedNovelId.value) ||
      props.novels[0] ||
      null,
  );

  const selectedTasks = computed(() =>
    tasks.value.filter(
      (task) =>
        !selectedNovelId.value ||
        !task.novel_id ||
        task.novel_id === selectedNovelId.value,
    ),
  );

  const selectedCheckpoints = computed(() =>
    checkpoints.value.filter(
      (checkpoint) =>
        !selectedNovelId.value || checkpoint.novel_id === selectedNovelId.value,
    ),
  );

  const activeTaskCount = computed(
    () =>
      selectedTasks.value.filter(
        (task) =>
          ["running", "pending", "paused"].includes(task.status) &&
          !task.is_done,
      ).length,
  );

  const failedTaskCount = computed(
    () =>
      selectedTasks.value.filter((task) =>
        ["failed", "cancelled", "completed_with_issues"].includes(task.status),
      ).length,
  );

  const checkpointCount = computed(() => selectedCheckpoints.value.length);

  const operationsHealthLevel = computed(
    () => operationsSummary.value?.health?.level || "unknown",
  );

  const operationsHealthLevelLabel = computed(() =>
    formatOperationsHealthLevelLabel(operationsHealthLevel.value),
  );

  const operationsTaskLabel = computed(() =>
    levelLabel(operationsSummary.value?.summary?.task_health_level),
  );
  const operationsReadinessLabel = computed(() =>
    readinessStatusLabel(operationsSummary.value?.summary?.readiness_status),
  );
  const operationsSemanticLabel = computed(() =>
    semanticStatusLabel(operationsSummary.value?.summary?.semantic_status),
  );
  const operationsNarrativeLabel = computed(() =>
    narrativeStatusLabel(
      operationsSummary.value?.summary?.narrative_context_status,
    ),
  );
  const operationsGoNoGoLabel = computed(() =>
    savedStatusLabel(
      operationsSummary.value?.summary?.narrative_go_no_go_saved,
    ),
  );
  const operationsShadowPromptLabel = computed(() =>
    savedStatusLabel(
      operationsSummary.value?.summary?.narrative_shadow_prompt_audit_saved,
    ),
  );
  const operationActions = computed(() =>
    (operationsSummary.value?.manual_actions || []).slice(0, 4),
  );

  const taskHint = computed(() =>
    workspaceTaskHint({
      activeTaskCount: activeTaskCount.value,
      checkpointCount: checkpointCount.value,
      failedTaskCount: failedTaskCount.value,
    }),
  );

  const nextActions = computed(() =>
    workspaceNextActions({
      checkpointCount: checkpointCount.value,
      readiness: readiness.value,
    }),
  );

  async function loadReadiness() {
    if (!selectedNovelId.value) return;
    readinessLoading.value = true;
    readiness.value = null;
    try {
      const res = await axios.get(
        `/novels/${selectedNovelId.value}/publish-readiness`,
        { silent: true },
      );
      readiness.value = workspaceResponseData(res.data);
    } catch {
      readiness.value = null;
    } finally {
      readinessLoading.value = false;
    }
  }

  async function refreshWorkspace() {
    loading.value = true;
    try {
      const [taskRes, checkpointRes, operationsRes] = await Promise.all([
        axios.get("/generator/task-snapshots", { silent: true }),
        axios.get("/generator/checkpoints", { silent: true }),
        axios.get(operationsSummaryUrl(selectedNovelId.value), {
          silent: true,
        }),
      ]);
      tasks.value = normalizeTasksPayload(
        workspaceResponseData(taskRes.data, []),
      );
      checkpoints.value = workspaceResponseData(checkpointRes.data, []);
      operationsSummary.value = workspaceResponseData(operationsRes.data);
      await loadReadiness();
    } catch {
      showToast("工作台刷新失败", "warning");
    } finally {
      loading.value = false;
    }
  }

  function runOperationAction(action) {
    emit(operationActionEvent(action), selectedNovelId.value);
  }

  function runNextAction(action) {
    emit(action.event, selectedNovelId.value);
  }

  watch(
    () => props.novels,
    (novels) => {
      if (!selectedNovelId.value && novels.length > 0) {
        selectedNovelId.value = novels[0].id;
        refreshWorkspace();
      }
    },
    { immediate: true },
  );

  watch(selectedNovelId, (novelId, previousNovelId) => {
    if (previousNovelId && novelId && novelId !== previousNovelId) {
      refreshWorkspace();
    }
  });

  return {
    activeTaskCount,
    checkpointCount,
    failedTaskCount,
    loading,
    nextActions,
    operationActions,
    operationsGoNoGoLabel,
    operationsHealthLevel,
    operationsHealthLevelLabel,
    operationsNarrativeLabel,
    operationsReadinessLabel,
    operationsSemanticLabel,
    operationsShadowPromptLabel,
    operationsSummary,
    operationsTaskLabel,
    readiness,
    readinessLoading,
    refreshWorkspace,
    runNextAction,
    runOperationAction,
    selectedNovel,
    selectedNovelId,
    taskHint,
  };
}
