import { computed, onMounted, ref } from "vue";
import axios from "../utils/axios";
import { useGenerationTaskCenterActions } from "./useGenerationTaskCenterActions";
import {
  buildEventTypeOptions,
  buildTaskEventsRequestPath,
  buildTaskEventsState,
  buildTaskMonitorRequestPath,
  buildTimelineSummary,
  checkpointsFromResponse,
  defaultTaskEventPagination,
  EVENT_PAGE_SIZE,
  filterByNovelId,
  filterTaskEvents,
  hasTaskEventFilters,
  hiddenFinishedTaskCount,
  visibleTasksForOverview,
  monitorAttentionRows as buildMonitorAttentionRows,
  monitorHealthStatus,
  monitorMetricRows,
  monitorSummaryFromResponse,
  nextTaskEventsOffset,
  orphanCheckpointsForTasks,
  taskEventsPayloadFromResponse,
  tasksFromResponse,
} from "../utils/taskCenter";
import { showToast } from "../utils/toast";

export function useGenerationTaskCenter(props, emit) {
  const tasks = ref([]);
  const checkpoints = ref([]);
  const taskEvents = ref([]);
  const taskEventPagination = ref(defaultTaskEventPagination());
  const monitorSummary = ref(null);
  const loading = ref(false);
  const eventLoading = ref(false);
  const eventTimeRangeFilter = ref("all");
  const showFinishedTasks = ref(false);
  const eventTaskTypeFilter = ref("");
  const eventSeverityFilter = ref("");
  const eventTypeFilter = ref("");

  const novelTasks = computed(() =>
    filterByNovelId(tasks.value, props.novelId),
  );
  const filteredTasks = computed(() =>
    visibleTasksForOverview(novelTasks.value, showFinishedTasks.value),
  );
  const hiddenFinishedTasks = computed(() =>
    hiddenFinishedTaskCount(novelTasks.value),
  );

  const filteredCheckpoints = computed(() =>
    filterByNovelId(checkpoints.value, props.novelId),
  );

  const filteredTaskEvents = computed(() =>
    filterTaskEvents(taskEvents.value, {
      novelId: props.novelId,
      taskType: eventTaskTypeFilter.value,
      severity: eventSeverityFilter.value,
      eventType: eventTypeFilter.value,
    }),
  );

  const visibleTaskEvents = computed(() => filteredTaskEvents.value);

  const hasEventFilters = computed(() =>
    hasTaskEventFilters(eventFilters.value),
  );

  const showTaskTimeline = computed(
    () =>
      taskEvents.value.length > 0 ||
      filteredTaskEvents.value.length > 0 ||
      hasEventFilters.value,
  );

  const eventTypeOptions = computed(() =>
    buildEventTypeOptions(taskEvents.value),
  );

  const timelineSummary = computed(() => {
    return buildTimelineSummary(
      filteredTaskEvents.value,
      taskEventPagination.value,
    );
  });

  const monitorHealth = computed(() =>
    monitorHealthStatus(monitorSummary.value),
  );

  const monitorAttentionRows = computed(() =>
    buildMonitorAttentionRows(monitorSummary.value, novelTasks.value),
  );

  const monitorMetrics = computed(() =>
    monitorMetricRows(monitorSummary.value),
  );

  const eventFilters = computed(() => ({
    timeRange: eventTimeRangeFilter.value,
    taskType: eventTaskTypeFilter.value,
    severity: eventSeverityFilter.value,
    eventType: eventTypeFilter.value,
  }));

  const orphanCheckpoints = computed(() =>
    orphanCheckpointsForTasks(filteredCheckpoints.value, novelTasks.value),
  );

  function applyTaskEventsPayload(payload, { append = false } = {}) {
    const nextState = buildTaskEventsState(payload, taskEvents.value, {
      append,
    });
    taskEvents.value = nextState.events;
    taskEventPagination.value = nextState.pagination;
  }

  function toggleFinishedTasks() {
    showFinishedTasks.value = !showFinishedTasks.value;
  }

  function checkpointForTask(taskId) {
    return filteredCheckpoints.value.find(
      (checkpoint) => checkpoint.task_id === taskId,
    );
  }

  function taskEventsRequestPath(offset = 0) {
    return buildTaskEventsRequestPath({
      novelId: props.novelId,
      limit: EVENT_PAGE_SIZE,
      offset,
      timeRange: eventTimeRangeFilter.value,
      taskType: eventTaskTypeFilter.value,
      severity: eventSeverityFilter.value,
      eventType: eventTypeFilter.value,
    });
  }

  function taskMonitorRequestPath() {
    return buildTaskMonitorRequestPath({ novelId: props.novelId });
  }

  async function refreshTaskEvents() {
    eventLoading.value = true;
    try {
      const eventRes = await axios.get(taskEventsRequestPath(0));
      applyTaskEventsPayload(taskEventsPayloadFromResponse(eventRes.data));
    } catch (error) {
      console.error("刷新任务事件失败:", error);
      showToast("刷新任务事件失败", "error");
    } finally {
      eventLoading.value = false;
    }
  }

  async function loadMoreTaskEvents() {
    if (!taskEventPagination.value.has_more || eventLoading.value) return;
    const nextOffset = nextTaskEventsOffset(
      taskEventPagination.value,
      taskEvents.value.length,
    );
    eventLoading.value = true;
    try {
      const eventRes = await axios.get(taskEventsRequestPath(nextOffset));
      applyTaskEventsPayload(taskEventsPayloadFromResponse(eventRes.data), {
        append: true,
      });
    } catch (error) {
      console.error("加载更多任务事件失败:", error);
      showToast("加载更多任务事件失败", "error");
    } finally {
      eventLoading.value = false;
    }
  }

  async function clearEventFilters() {
    eventTimeRangeFilter.value = "all";
    eventTaskTypeFilter.value = "";
    eventSeverityFilter.value = "";
    eventTypeFilter.value = "";
    await refreshTaskEvents();
  }

  async function updateEventFilter({ name, value }) {
    const filterTargets = {
      timeRange: eventTimeRangeFilter,
      taskType: eventTaskTypeFilter,
      severity: eventSeverityFilter,
      eventType: eventTypeFilter,
    };
    if (!filterTargets[name]) return;
    filterTargets[name].value = value;
    await refreshTaskEvents();
  }

  async function refreshTasks() {
    loading.value = true;
    try {
      const [taskRes, checkpointRes, eventRes, monitorRes] = await Promise.all([
        axios.get("/generator/task-snapshots"),
        axios.get("/generator/checkpoints"),
        axios.get(taskEventsRequestPath(0)),
        axios.get(taskMonitorRequestPath()),
      ]);
      tasks.value = tasksFromResponse(taskRes.data);
      checkpoints.value = checkpointsFromResponse(checkpointRes.data);
      applyTaskEventsPayload(taskEventsPayloadFromResponse(eventRes.data));
      monitorSummary.value = monitorSummaryFromResponse(monitorRes.data);
    } catch (error) {
      console.error("刷新生成任务失败:", error);
      showToast("刷新生成任务失败", "error");
    } finally {
      loading.value = false;
    }
  }

  const {
    actionTaskId,
    detailFor,
    detailLoadingTaskId,
    postTaskAction,
    resumeCheckpoint,
    toggleTaskDetail,
  } = useGenerationTaskCenterActions({ emit, refreshTasks });

  onMounted(() => {
    refreshTasks();
  });

  return {
    actionTaskId,
    checkpointForTask,
    clearEventFilters,
    detailFor,
    detailLoadingTaskId,
    eventFilters,
    eventLoading,
    eventTypeOptions,
    filteredCheckpoints,
    filteredTasks,
    hasEventFilters,
    hiddenFinishedTaskCount: hiddenFinishedTasks,
    showFinishedTasks,
    toggleFinishedTasks,
    loadMoreTaskEvents,
    loading,
    monitorAttentionRows,
    monitorHealth,
    monitorMetrics,
    monitorSummary,
    orphanCheckpoints,
    postTaskAction,
    refreshTasks,
    resumeCheckpoint,
    showTaskTimeline,
    taskEventPagination,
    taskEvents,
    timelineSummary,
    toggleTaskDetail,
    updateEventFilter,
    visibleTaskEvents,
  };
}
