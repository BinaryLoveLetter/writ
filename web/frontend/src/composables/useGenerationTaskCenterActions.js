/* eslint-disable no-console */
import { ref } from "vue";
import axios from "../utils/axios";
import {
  bodyForAction,
  removeTaskDetail,
  routeForAction,
  taskDetailResponseData,
  taskDetailKey,
  taskDetailRequestPath,
  withTaskDetail,
} from "../utils/taskCenter";
import { showToast } from "../utils/toast";

export function useGenerationTaskCenterActions({ emit, refreshTasks }) {
  const actionTaskId = ref("");
  const detailLoadingTaskId = ref("");
  const taskDetails = ref({});

  function detailFor(task) {
    return taskDetails.value[taskDetailKey(task)] || null;
  }

  async function postTaskAction(action, task) {
    const taskId = task.task_id;
    const route = routeForAction(action, task);
    const body = bodyForAction(action, task);
    if (!route) return;
    actionTaskId.value = taskId;
    try {
      if (body) {
        await axios.post(route, body);
      } else {
        await axios.post(route);
      }
      showToast("任务状态已更新", "success");
      await refreshTasks();
      emit("task-changed");
    } catch (error) {
      console.error("更新任务状态失败:", error);
      showToast("任务操作失败", "error");
    } finally {
      actionTaskId.value = "";
    }
  }

  async function toggleTaskDetail(task) {
    const key = taskDetailKey(task);
    if (taskDetails.value[key]) {
      taskDetails.value = removeTaskDetail(taskDetails.value, task);
      return;
    }

    detailLoadingTaskId.value = task.task_id;
    try {
      const response = await axios.get(taskDetailRequestPath(task));
      taskDetails.value = withTaskDetail(
        taskDetails.value,
        task,
        taskDetailResponseData(response.data),
      );
    } catch (error) {
      console.error("获取任务详情失败:", error);
      showToast("获取任务详情失败", "error");
    } finally {
      detailLoadingTaskId.value = "";
    }
  }

  async function resumeCheckpoint(taskId) {
    actionTaskId.value = taskId;
    try {
      await axios.post(`/generator/resume/${taskId}`);
      showToast("断点恢复已启动", "success");
      await refreshTasks();
      emit("task-changed");
    } catch (error) {
      console.error("断点恢复失败:", error);
      showToast("断点恢复失败", "error");
    } finally {
      actionTaskId.value = "";
    }
  }

  return {
    actionTaskId,
    detailFor,
    detailLoadingTaskId,
    postTaskAction,
    resumeCheckpoint,
    taskDetails,
    toggleTaskDetail,
  };
}
