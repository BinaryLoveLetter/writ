import { ref } from "vue";
import axios from "../utils/axios";
import { showToast } from "../utils/toast";
import {
  chapterInterventionResponseData,
  isRevisionBatchTerminal,
  rollbackRevisionPayload,
  revisionBatchStartLimit,
  revisionBatchTerminalToast,
  revisionDraftTarget,
} from "../utils/chapterInterventionView";

export function useChapterInterventionActions({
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
}) {
  const revisionBatchPollTimer = ref(null);

  async function createRevisionDraft() {
    if (!novelId.value || !queuePreview.value) return;
    const target = revisionDraftTarget(queuePreview.value);
    if (!target?.chapter_number) return;
    draftLoading.value = true;
    try {
      const res = await axios.post(
        `/chapters/self-check-queue/${novelId.value}/revision-draft`,
        {
          chapter_number: target.chapter_number,
          confirm_llm: true,
        },
      );
      revisionDraft.value = chapterInterventionResponseData(res.data);
      revisionApplyResult.value = null;
      rollbackResult.value = null;
      showToast("修订草稿已生成，尚未覆盖正文", "success");
    } catch {
      showToast("修订草稿生成失败", "warning");
    } finally {
      draftLoading.value = false;
    }
  }

  async function applyRevisionDraft() {
    if (!novelId.value || !revisionDraft.value?.draft_content) return;
    applyLoading.value = true;
    try {
      const res = await axios.post(
        `/chapters/self-check-queue/${novelId.value}/revision-apply`,
        {
          chapter_number: revisionDraft.value.chapter_number,
          draft_content: revisionDraft.value.draft_content,
          confirm_apply: true,
          rerun_self_check: true,
          confirm_llm: true,
        },
      );
      revisionApplyResult.value = chapterInterventionResponseData(res.data);
      rollbackResult.value = null;
      await refreshInterventionData();
      showToast("修订草稿已应用，已保留回滚快照", "success");
    } catch {
      showToast("修订草稿应用失败", "warning");
    } finally {
      applyLoading.value = false;
    }
  }

  async function rollbackRevision() {
    if (!revisionApplyResult.value?.revision_id) return;
    rollbackLoading.value = true;
    try {
      const res = await rollbackRevisionRequest(
        revisionApplyResult.value.revision_id,
      );
      rollbackResult.value = chapterInterventionResponseData(res.data);
      await refreshInterventionData();
      showToast("本次修订已回滚", "success");
    } catch {
      showToast("修订回滚失败", "warning");
    } finally {
      rollbackLoading.value = false;
    }
  }

  async function executeRevisionBatch() {
    if (!novelId.value || !queuePreview.value) return;
    const limit = revisionBatchStartLimit(queuePreview.value);
    batchLoading.value = true;
    stopRevisionBatchPolling();
    try {
      const res = await axios.post(
        `/chapters/self-check-queue/${novelId.value}/revision-batch/start`,
        {
          limit,
          confirm_llm: true,
          max_llm_calls: limit * 2,
          auto_apply: true,
          rerun_self_check: true,
        },
      );
      revisionBatchResult.value = chapterInterventionResponseData(res.data);
      batchRollbackResults.value = {};
      showToast("批量修订任务已启动", "success");
      if (isRevisionBatchTerminal(revisionBatchResult.value?.status)) {
        await handleRevisionBatchTerminal();
      } else {
        scheduleRevisionBatchPolling();
      }
    } catch {
      showToast("批量修订低分章节失败", "warning");
      batchLoading.value = false;
    }
  }

  async function loadRevisionBatchStatus() {
    const batchId = revisionBatchResult.value?.batch_id;
    if (!batchId) return;
    try {
      const res = await axios.get(`/chapters/revision-batches/${batchId}`);
      revisionBatchResult.value = chapterInterventionResponseData(res.data);
      if (isRevisionBatchTerminal(revisionBatchResult.value?.status)) {
        stopRevisionBatchPolling();
        await handleRevisionBatchTerminal();
        return;
      }
      scheduleRevisionBatchPolling();
    } catch {
      stopRevisionBatchPolling();
      batchLoading.value = false;
      showToast("批量修订状态刷新失败", "warning");
    }
  }

  async function cancelRevisionBatch() {
    const batchId = revisionBatchResult.value?.batch_id;
    if (!batchId) return;
    batchControlLoading.value = true;
    stopRevisionBatchPolling();
    try {
      const res = await axios.post(
        `/chapters/revision-batches/${batchId}/cancel`,
        {
          confirm_cancel: true,
        },
      );
      revisionBatchResult.value = chapterInterventionResponseData(res.data);
      if (isRevisionBatchTerminal(revisionBatchResult.value?.status)) {
        await handleRevisionBatchTerminal();
      } else {
        batchLoading.value = true;
        scheduleRevisionBatchPolling();
        showToast("已请求取消批量修订任务", "success");
      }
    } catch {
      showToast("取消批量修订任务失败", "warning");
    } finally {
      batchControlLoading.value = false;
    }
  }

  async function handleRevisionBatchTerminal() {
    batchLoading.value = false;
    await refreshInterventionData();
    showToast(
      revisionBatchTerminalToast(revisionBatchResult.value?.status),
      "success",
    );
  }

  async function retryRevisionBatch() {
    await runRevisionBatchControl({
      failureMessage: "重试批量修订失败项失败",
      path: "retry-failed",
      successMessage: "已重试批量修订失败项",
    });
  }

  async function resumeRevisionBatch() {
    await runRevisionBatchControl({
      body: { confirm_resume: true },
      failureMessage: "恢复批量修订任务失败",
      path: "resume",
      successMessage: "已恢复批量修订任务",
    });
  }

  async function runRevisionBatchControl({
    body,
    failureMessage,
    path,
    successMessage,
  }) {
    const batchId = revisionBatchResult.value?.batch_id;
    if (!batchId) return;
    batchControlLoading.value = true;
    batchLoading.value = true;
    stopRevisionBatchPolling();
    try {
      const url = `/chapters/revision-batches/${batchId}/${path}`;
      const res =
        body === undefined
          ? await axios.post(url)
          : await axios.post(url, body);
      revisionBatchResult.value = chapterInterventionResponseData(res.data);
      showToast(successMessage, "success");
      scheduleRevisionBatchPolling();
    } catch {
      batchLoading.value = false;
      showToast(failureMessage, "warning");
    } finally {
      batchControlLoading.value = false;
    }
  }

  function scheduleRevisionBatchPolling() {
    stopRevisionBatchPolling();
    if (
      !revisionBatchResult.value?.batch_id ||
      isRevisionBatchTerminal(revisionBatchResult.value?.status)
    ) {
      batchLoading.value = false;
      return;
    }
    revisionBatchPollTimer.value = window.setTimeout(() => {
      loadRevisionBatchStatus();
    }, 1200);
  }

  function stopRevisionBatchPolling() {
    if (revisionBatchPollTimer.value) {
      window.clearTimeout(revisionBatchPollTimer.value);
      revisionBatchPollTimer.value = null;
    }
  }

  async function rollbackBatchRevision(item) {
    if (!item?.revision_id) return;
    rollbackLoading.value = true;
    try {
      const res = await rollbackRevisionRequest(item.revision_id);
      batchRollbackResults.value = {
        ...batchRollbackResults.value,
        [item.revision_id]: chapterInterventionResponseData(res.data),
      };
      await refreshInterventionData();
      showToast("批量修订项已回滚", "success");
    } catch {
      showToast("批量修订项回滚失败", "warning");
    } finally {
      rollbackLoading.value = false;
    }
  }

  async function undoRevisionBatchItem(item) {
    const batchId = revisionBatchResult.value?.batch_id;
    const chapterNumber = Number(
      item?.chapter_number ?? item?.chapterNumber ?? 0,
    );
    if (!batchId || !chapterNumber) return;
    rollbackLoading.value = true;
    try {
      const res = await axios.post(
        `/chapters/revision-batches/${batchId}/items/${chapterNumber}/undo`,
        { confirm_undo: true },
      );
      revisionBatchResult.value = chapterInterventionResponseData(res.data);
      await refreshInterventionData();
      showToast("该章修订已撤销", "success");
    } catch {
      showToast("撤销该章修订失败", "warning");
    } finally {
      rollbackLoading.value = false;
    }
  }

  async function undoRevisionBatch() {
    const batchId = revisionBatchResult.value?.batch_id;
    if (!batchId) return;
    rollbackLoading.value = true;
    try {
      const res = await axios.post(
        `/chapters/revision-batches/${batchId}/undo`,
        { confirm_undo: true },
      );
      revisionBatchResult.value = chapterInterventionResponseData(res.data);
      await refreshInterventionData();
      showToast("整批修订已撤销", "success");
    } catch {
      showToast("撤销整批修订失败", "warning");
    } finally {
      rollbackLoading.value = false;
    }
  }

  async function executeSelfCheckQueue() {
    if (!novelId.value || !queuePreview.value) return;
    executeLoading.value = true;
    try {
      const res = await axios.post(
        `/chapters/self-check-queue/${novelId.value}/execute`,
        {
          action_type: queuePreview.value.action_type || "all",
          limit: queuePreview.value.summary?.total_items || 5,
          confirm_llm: true,
          max_llm_calls: queuePreview.value.summary?.estimated_llm_calls || 1,
        },
      );
      executionResult.value = chapterInterventionResponseData(res.data);
      await loadInterventions();
      showToast("自检队列执行完成", "success");
    } catch {
      showToast("自检队列执行失败", "warning");
    } finally {
      executeLoading.value = false;
    }
  }

  function rollbackRevisionRequest(revisionId) {
    return axios.post(
      `/chapters/revisions/${revisionId}/rollback`,
      rollbackRevisionPayload(),
    );
  }

  return {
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
  };
}
