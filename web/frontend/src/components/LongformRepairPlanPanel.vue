<template>
  <section
    class="longform-repair gothic-card"
    data-testid="longform-repair-plan-panel"
    aria-label="千万字修复计划"
  >
    <div class="repair-header">
      <div>
        <h3 class="cinnabar-text">长篇修复计划</h3>
        <p>汇总发布阻断、自检队列、千万字闸门和修复后重试条件</p>
      </div>
      <button
        type="button"
        class="btn-gothic btn-small"
        data-testid="longform-repair-refresh"
        :disabled="loading"
        @click="loadPlan"
      >
        {{ loading ? "刷新中..." : "刷新" }}
      </button>
    </div>

    <div v-if="loading && !plan" class="repair-empty">正在加载修复计划...</div>
    <div v-else-if="errorMessage" class="repair-error">
      {{ errorMessage }}
    </div>

    <template v-if="plan">
      <div class="repair-summary" data-testid="repair-plan-summary">
        <span :class="`status-${summary.status || 'unknown'}`">
          {{ repairPlanStatusText(summary.status) }}
        </span>
        <span>修复项 {{ summary.total_items || 0 }}</span>
        <span>blocker {{ summary.blocker_items || 0 }}</span>
        <span>警告 {{ summary.warning_items || 0 }}</span>
        <span>LLM {{ summary.llm_required_items || 0 }}</span>
        <span>
          重试 {{ summary.retry_allowed_after_repair ? "可准备" : "受阻" }}
        </span>
      </div>

      <div v-if="actions.length" class="repair-actions">
        <button
          v-for="action in actions"
          v-show="canRunLocalRepairAction(action)"
          :key="`run-${action.type}`"
          type="button"
          class="btn-gothic btn-small"
          :data-testid="`repair-action-${action.type}`"
          :disabled="actionLoadingType === action.type"
          @click="runAction(action)"
        >
          {{ actionLoadingType === action.type ? "执行中..." : action.label }}
        </button>
        <a
          v-for="action in linkedActions"
          :key="`link-${action.type}`"
          class="repair-target-link"
          :href="normalizeRepairTarget(action.target)"
          target="_blank"
          rel="noreferrer"
        >
          {{ action.label }}
          <small v-if="action.requires_llm">会调用 LLM</small>
        </a>
        <span
          v-for="action in pendingActions"
          :key="`pending-${action.type}`"
          class="repair-action-note"
        >
          {{ action.label }}
          <small>{{ repairTargetText(action.target) }}</small>
        </span>
      </div>

      <div
        v-if="lastActionResult"
        class="action-result"
        data-testid="repair-action-result"
      >
        {{ lastActionResult.label }}：{{ lastActionResult.status }}
      </div>

      <div
        v-if="executionQueue"
        class="execution-queue"
        data-testid="repair-execution-queue"
      >
        <div class="execution-head">
          <div>
            <h4>执行队列</h4>
            <span>
              {{ executionSummary.total_steps || 0 }} 步 /
              {{ executionSummary.ready_steps || 0 }} 个可执行
            </span>
          </div>
          <button
            type="button"
            class="btn-gothic btn-small"
            data-testid="repair-execution-refresh"
            :disabled="executionLoading"
            @click="loadExecutionQueue"
          >
            {{ executionLoading ? "刷新中..." : "刷新队列" }}
          </button>
        </div>

        <div class="execution-steps">
          <div
            v-for="step in executionSteps"
            :key="repairExecutionStepKey(step)"
            class="execution-step"
            :class="step.status"
            data-testid="repair-execution-step"
          >
            <div>
              <strong>{{ step.label }}</strong>
              <small>{{ step.reason }}</small>
            </div>
            <span>{{ repairExecutionStepStatusText(step.status) }}</span>
          </div>
        </div>

        <div class="execution-controls">
          <button
            type="button"
            class="btn-gothic btn-small"
            data-testid="repair-execute-local-gates"
            :disabled="executionLoading"
            @click="executeRepair({ run_local_gates: true })"
          >
            重跑本地 gate
          </button>
          <label
            v-if="canExecuteSelfChecks || canStartRevisionBatch"
            class="confirm-llm"
          >
            <input v-model="confirmLlmRepair" type="checkbox" />
            <span>确认 LLM 修复动作</span>
          </label>
          <button
            v-if="canExecuteSelfChecks"
            type="button"
            class="btn-gothic btn-small btn-primary"
            data-testid="repair-execute-self-checks"
            :disabled="executionLoading || !confirmLlmRepair"
            @click="
              executeRepair({
                run_local_gates: false,
                execute_self_checks: true,
                confirm_llm: confirmLlmRepair,
              })
            "
          >
            补跑自检
          </button>
          <button
            v-if="canStartRevisionBatch"
            type="button"
            class="btn-gothic btn-small btn-primary"
            data-testid="repair-start-revision-batch"
            :disabled="executionLoading || !confirmLlmRepair"
            @click="
              executeRepair({
                run_local_gates: false,
                start_revision_batch: true,
                confirm_llm: confirmLlmRepair,
              })
            "
          >
            创建修订批次
          </button>
        </div>

        <div
          v-if="executionResult"
          class="action-result"
          data-testid="repair-execution-result"
        >
          执行 {{ executionResult.summary?.executed_count || 0 }} 步，完成
          {{ executionResult.summary?.completed_count || 0 }}，调度
          {{ executionResult.summary?.scheduled_count || 0 }}
        </div>
      </div>

      <div class="longform-run-control" data-testid="longform-run-control">
        <div class="execution-head">
          <div>
            <h4>长跑总控</h4>
            <span v-if="latestLongformRun">
              {{ repairPlanStatusText(latestLongformRun.status) }} /
              {{ latestLongformRun.phase || "created" }}
            </span>
            <span v-else>尚未创建长跑 run</span>
          </div>
          <button
            type="button"
            class="btn-gothic btn-small"
            data-testid="longform-run-refresh"
            :disabled="longformRunLoading"
            @click="loadLongformRuns"
          >
            {{ longformRunLoading ? "刷新中..." : "刷新总控" }}
          </button>
        </div>

        <div v-if="latestLongformRun" class="run-summary">
          <span>目标 {{ latestLongformRun.target_chapters || 0 }} 章</span>
          <span>单章 {{ latestLongformRun.chapter_length || 0 }} 字</span>
          <span>
            最新批次 {{ latestLongformRun.latest_batch_id || "未创建" }}
          </span>
          <span
            v-if="latestLongformBatch"
            data-testid="longform-run-latest-batch"
          >
            批次状态 {{ repairPlanStatusText(latestLongformBatch.status) }}
          </span>
          <span
            v-if="longformNextActionText"
            data-testid="longform-run-next-action"
          >
            下一步 {{ longformNextActionText }}
          </span>
        </div>

        <div class="execution-controls">
          <button
            type="button"
            class="btn-gothic btn-small"
            data-testid="longform-run-create"
            :disabled="longformRunLoading"
            @click="createLongformRun"
          >
            创建长跑
          </button>
          <button
            v-if="latestLongformRun"
            type="button"
            class="btn-gothic btn-small"
            data-testid="longform-run-reconcile"
            :disabled="longformRunLoading || longformRunStatusLoading"
            @click="reconcileLongformRun"
          >
            {{ longformRunStatusLoading ? "巡检中..." : "巡检一次" }}
          </button>
          <button
            v-if="latestLongformRun"
            type="button"
            class="btn-gothic btn-small btn-primary"
            data-testid="longform-run-advance"
            :disabled="longformRunLoading"
            @click="advanceLongformRun"
          >
            推进一轮
          </button>
          <label v-if="latestLongformRun" class="confirm-llm">
            <input v-model="confirmRunStart" type="checkbox" />
            <span>确认创建生成批次</span>
          </label>
          <label v-if="latestLongformRun" class="confirm-llm">
            <input v-model="confirmRunLlmRepairs" type="checkbox" />
            <span>确认 LLM 修复</span>
          </label>
          <label
            v-if="latestLongformRun && confirmRunStart"
            class="confirm-llm"
          >
            <input v-model="autoStartBatch" type="checkbox" />
            <span>同时启动批次</span>
          </label>
        </div>

        <div
          v-if="longformRunResult"
          class="action-result"
          data-testid="longform-run-result"
        >
          {{ longformRunResultText }}
        </div>
      </div>

      <div class="repair-batches">
        <details
          v-for="batch in repairBatches"
          :key="batch.name"
          class="repair-batch"
          :open="batch.item_count > 0 && batch.status !== 'ready'"
        >
          <summary>
            <span>
              <strong>{{ batch.label }}</strong>
              <small>{{ repairPlanStatusText(batch.status) }}</small>
            </span>
            <span>
              {{ batch.item_count || 0 }} 项 / blocker
              {{ batch.blocker_count || 0 }}
            </span>
          </summary>

          <div v-if="!batch.items?.length" class="repair-empty compact">
            暂无修复项。
          </div>
          <div v-else class="repair-items">
            <article
              v-for="item in batch.items"
              :key="repairPlanItemKey(item)"
              class="repair-item"
              :class="item.severity"
              data-testid="repair-plan-item"
            >
              <div class="item-title-line">
                <span class="severity-badge">
                  {{ repairPlanSeverityText(item.severity) }}
                </span>
                <strong>{{ item.label }}</strong>
                <button
                  v-if="item.chapter_number"
                  type="button"
                  class="chapter-pill"
                  data-testid="repair-item-chapter"
                  :aria-label="`打开第${item.chapter_number}章`"
                  @click="$emit('open-chapter-number', item.chapter_number)"
                >
                  #{{ item.chapter_number }}
                </button>
                <span v-if="item.requires_llm" class="llm-badge">
                  会调用 LLM
                </span>
                <span v-if="item.requires_manual_review" class="manual-badge">
                  需人工复核
                </span>
              </div>
              <p>{{ item.reason }}</p>
              <small v-if="item.suggestion">{{ item.suggestion }}</small>
              <div v-if="item.issue_codes?.length" class="issue-code-list">
                <code v-for="code in item.issue_codes" :key="code">
                  {{ code }}
                </code>
              </div>
              <div class="item-footer">
                <span>{{ repairPlanSourceText(item.source) }}</span>
                <a
                  v-if="isConcreteRepairTarget(item.target)"
                  class="repair-target-link"
                  :href="normalizeRepairTarget(item.target)"
                  target="_blank"
                  rel="noreferrer"
                >
                  {{ repairTargetText(item.target) }}
                </a>
              </div>
            </article>
          </div>
        </details>
      </div>

      <div class="retry-box" data-testid="repair-retry-state">
        <div>
          <strong>修复后重试</strong>
          <span>
            {{
              retryAfterRepair.allowed
                ? "blocker 清零后可重试失败批次"
                : retryAfterRepair.blocked_reason || "仍不可重试"
            }}
          </span>
        </div>
        <div v-if="retryTargets.length" class="retry-targets">
          <a
            v-for="target in retryTargets"
            :key="target"
            class="repair-target-link"
            :href="target"
            target="_blank"
            rel="noreferrer"
          >
            {{ repairTargetText(target) }}
          </a>
        </div>
      </div>
    </template>
  </section>
</template>

<script setup>
import { computed, onMounted, ref, watch } from "vue";
import axios from "../utils/axios";
import {
  apiRequestPathFromRepairTarget,
  canRunLocalRepairAction,
  hasRepairExecutionStep,
  isConcreteRepairTarget,
  longformRepairPlanResponseData,
  normalizeRepairTarget,
  repairExecutionStepKey,
  repairExecutionStepStatusText,
  repairPlanItemKey,
  repairPlanSeverityText,
  repairPlanSourceText,
  repairPlanStatusText,
  repairTargetText,
} from "../utils/longformRepairPlanView";
import { showToast } from "../utils/toast";

defineOptions({ name: "LongformRepairPlanPanel" });

const props = defineProps({
  novelId: { type: [String, Number], default: "" },
});

defineEmits(["open-chapter-number"]);

const plan = ref(null);
const loading = ref(false);
const errorMessage = ref("");
const actionLoadingType = ref("");
const lastActionResult = ref(null);
const executionQueue = ref(null);
const executionResult = ref(null);
const executionLoading = ref(false);
const confirmLlmRepair = ref(false);
const longformRuns = ref([]);
const longformRunStatus = ref(null);
const longformRunResult = ref(null);
const longformRunLoading = ref(false);
const longformRunStatusLoading = ref(false);
const confirmRunStart = ref(false);
const confirmRunLlmRepairs = ref(false);
const autoStartBatch = ref(false);

const summary = computed(() => plan.value?.summary || {});
const repairBatches = computed(() => plan.value?.repair_batches || []);
const actions = computed(() => plan.value?.actions || []);
const retryAfterRepair = computed(() => plan.value?.retry_after_repair || {});
const executionSummary = computed(() => executionQueue.value?.summary || {});
const executionSteps = computed(() => executionQueue.value?.steps || []);
const canExecuteSelfChecks = computed(() =>
  hasRepairExecutionStep(executionQueue.value, "execute_self_check_queue"),
);
const canStartRevisionBatch = computed(() =>
  hasRepairExecutionStep(
    executionQueue.value,
    "prepare_low_score_revision_batch",
  ),
);
const retryTargets = computed(() =>
  (retryAfterRepair.value.targets || [])
    .map((target) => normalizeRepairTarget(target))
    .filter((target) => isConcreteRepairTarget(target)),
);
const linkedActions = computed(() =>
  actions.value.filter((action) => {
    if (canRunLocalRepairAction(action)) return false;
    return isConcreteRepairTarget(action.target);
  }),
);
const pendingActions = computed(() =>
  actions.value.filter((action) => {
    const target = normalizeRepairTarget(action.target);
    return Boolean(target && !isConcreteRepairTarget(target));
  }),
);
const latestLongformRun = computed(
  () => longformRunStatus.value?.run || longformRuns.value[0] || null,
);
const latestLongformBatch = computed(
  () => longformRunStatus.value?.latest_batch || null,
);
const longformNextAction = computed(
  () => longformRunStatus.value?.next_action || null,
);
const longformNextActionText = computed(() => {
  const action = longformNextAction.value;
  if (!action?.type) return "";
  return [
    action.label || action.type,
    action.batch_id ? `批次 ${action.batch_id}` : "",
    action.batch_status ? repairPlanStatusText(action.batch_status) : "",
    action.requires_llm ? "需显式确认" : "",
  ]
    .filter(Boolean)
    .join(" / ");
});
const longformRunResultText = computed(() => {
  const result = longformRunResult.value;
  if (!result) return "";
  const advance = result.advance_result || {};
  const run = result.run || result;
  if (advance.status) {
    return `推进结果：${repairPlanStatusText(advance.status)}${
      advance.batch_id ? ` / 批次 ${advance.batch_id}` : ""
    }`;
  }
  if (result.reason || (result.run && result.status)) {
    return `巡检结果：${repairPlanStatusText(run.status)} / ${repairPlanStatusText(
      result.reason || result.status,
    )}`;
  }
  return `长跑 run：${repairPlanStatusText(run.status)} / ${
    run.phase || "created"
  }`;
});

function planRequestPath() {
  return `/novels/${props.novelId}/longform-repair-plan?long_serial_mode=true&limit=20`;
}

function executionQueueRequestPath() {
  return `/novels/${props.novelId}/longform-repair-execution-queue?long_serial_mode=true&limit=20&revision_limit=3`;
}

function longformRunListRequestPath() {
  return `/novels/${props.novelId}/longform-runs?limit=5`;
}

function longformRunStatusRequestPath(runId) {
  return `/novels/${props.novelId}/longform-runs/${runId}`;
}

async function loadPlan() {
  if (!props.novelId) return;
  loading.value = true;
  errorMessage.value = "";
  try {
    const res = await axios.get(planRequestPath());
    plan.value = longformRepairPlanResponseData(res.data);
    await loadExecutionQueue();
    await loadLongformRuns();
  } catch (error) {
    console.error("加载长篇修复计划失败:", error);
    errorMessage.value = "长篇修复计划加载失败";
    showToast("长篇修复计划加载失败", "warning");
  } finally {
    loading.value = false;
  }
}

async function loadExecutionQueue() {
  if (!props.novelId) return;
  executionLoading.value = true;
  try {
    const res = await axios.get(executionQueueRequestPath());
    executionQueue.value = longformRepairPlanResponseData(res.data);
  } catch (error) {
    console.error("加载长篇修复执行队列失败:", error);
    showToast("长篇修复执行队列加载失败", "warning");
  } finally {
    executionLoading.value = false;
  }
}

async function loadLongformRuns() {
  if (!props.novelId) return;
  longformRunLoading.value = true;
  try {
    const res = await axios.get(longformRunListRequestPath());
    const data = longformRepairPlanResponseData(res.data, {});
    longformRuns.value = data.runs || [];
    const latest = longformRuns.value[0] || null;
    if (latest?.run_id) {
      await loadLongformRunStatus(latest.run_id);
    } else {
      longformRunStatus.value = null;
    }
  } catch (error) {
    console.error("加载长跑总控失败:", error);
    showToast("长跑总控加载失败", "warning");
  } finally {
    longformRunLoading.value = false;
  }
}

async function loadLongformRunStatus(runId = "") {
  if (!props.novelId || !runId) return;
  longformRunStatusLoading.value = true;
  try {
    const res = await axios.get(longformRunStatusRequestPath(runId));
    longformRunStatus.value = longformRepairPlanResponseData(res.data, null);
  } catch (error) {
    longformRunStatus.value = null;
    console.error("加载长跑 run 状态失败:", error);
    showToast("长跑 run 状态加载失败", "warning");
  } finally {
    longformRunStatusLoading.value = false;
  }
}

async function createLongformRun() {
  if (!props.novelId) return;
  longformRunLoading.value = true;
  try {
    const res = await axios.post(`/novels/${props.novelId}/longform-runs`, {
      long_serial_mode: true,
      smoke_chapters: 3,
      stable_batch_chapters: 30,
      advance_after_create: false,
    });
    longformRunResult.value = longformRepairPlanResponseData(res.data);
    showToast("长跑 run 已创建", "success");
    await loadLongformRuns();
  } catch (error) {
    console.error("创建长跑总控失败:", error);
    showToast("长跑 run 创建失败", "warning");
  } finally {
    longformRunLoading.value = false;
  }
}

async function advanceLongformRun() {
  if (!props.novelId || !latestLongformRun.value?.run_id) return;
  longformRunLoading.value = true;
  try {
    const res = await axios.post(
      `/novels/${props.novelId}/longform-runs/${latestLongformRun.value.run_id}/advance`,
      {
        confirm_start_generation: confirmRunStart.value,
        confirm_llm_repairs: confirmRunLlmRepairs.value,
        auto_start_batch: confirmRunStart.value && autoStartBatch.value,
        max_llm_calls: 10,
      },
    );
    longformRunResult.value = longformRepairPlanResponseData(res.data);
    showToast("长跑总控已推进", "success");
    await loadLongformRuns();
  } catch (error) {
    console.error("推进长跑总控失败:", error);
    showToast("长跑总控推进失败", "warning");
  } finally {
    longformRunLoading.value = false;
  }
}

async function reconcileLongformRun() {
  if (!props.novelId || !latestLongformRun.value?.run_id) return;
  longformRunLoading.value = true;
  try {
    const res = await axios.post(
      `/novels/${props.novelId}/longform-runs/${latestLongformRun.value.run_id}/reconcile`,
    );
    longformRunResult.value = longformRepairPlanResponseData(res.data);
    showToast("长跑巡检已完成", "success");
    await loadLongformRuns();
  } catch (error) {
    console.error("长跑巡检失败:", error);
    showToast("长跑巡检失败", "warning");
  } finally {
    longformRunLoading.value = false;
  }
}

async function executeRepair(payload = {}) {
  if (!props.novelId) return;
  executionLoading.value = true;
  try {
    const res = await axios.post(
      `/novels/${props.novelId}/longform-repair-execution`,
      {
        long_serial_mode: true,
        limit: 20,
        revision_limit: 3,
        max_llm_calls: 6,
        ...payload,
      },
    );
    executionResult.value = longformRepairPlanResponseData(res.data);
    showToast("修复执行已提交", "success");
    await loadPlan();
  } catch (error) {
    console.error("执行长篇修复队列失败:", error);
    showToast("修复执行失败", "warning");
  } finally {
    executionLoading.value = false;
  }
}

async function runAction(action) {
  const requestPath = apiRequestPathFromRepairTarget(action.target);
  if (!requestPath || action.requires_llm) return;
  actionLoadingType.value = action.type;
  try {
    const res = await axios.get(requestPath);
    const data = longformRepairPlanResponseData(res.data, {});
    lastActionResult.value = {
      label: action.label,
      status: actionResultStatusText(data),
    };
    showToast(`${action.label}已完成`, "success");
    await loadPlan();
  } catch (error) {
    console.error("执行修复计划动作失败:", error);
    showToast(`${action.label}执行失败`, "warning");
  } finally {
    actionLoadingType.value = "";
  }
}

function actionResultStatusText(data = {}) {
  const status =
    data.summary?.local_status ||
    data.summary?.status ||
    data.status ||
    (data.passed === true ? "ready" : "") ||
    (data.passed === false ? "blocked" : "");
  return repairPlanStatusText(status);
}

watch(
  () => props.novelId,
  () => {
    plan.value = null;
    lastActionResult.value = null;
    executionQueue.value = null;
    executionResult.value = null;
    confirmLlmRepair.value = false;
    longformRuns.value = [];
    longformRunStatus.value = null;
    longformRunResult.value = null;
    confirmRunStart.value = false;
    confirmRunLlmRepairs.value = false;
    autoStartBatch.value = false;
    loadPlan();
  },
);

onMounted(() => {
  loadPlan();
});
</script>

<style scoped>
.longform-repair {
  margin: 20px 0;
  padding: 22px;
}

.repair-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  margin-bottom: 16px;
}

.repair-header h3 {
  margin: 0 0 4px 0;
  font-size: 18px;
}

.repair-header p {
  margin: 0;
  color: var(--ink-light);
  font-size: 13px;
}

.repair-summary,
.repair-actions,
.retry-targets,
.issue-code-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.repair-summary {
  margin-bottom: 14px;
}

.repair-summary span,
.repair-action-note,
.llm-badge,
.manual-badge {
  padding: 4px 9px;
  border: 1px solid var(--border-ink);
  border-radius: 12px;
  color: var(--gold-light);
  background: rgba(212, 168, 67, 0.12);
  font-size: 12px;
}

.repair-summary .status-blocked {
  color: #ff9b9b;
  border-color: rgba(244, 67, 54, 0.45);
  background: rgba(244, 67, 54, 0.14);
}

.repair-summary .status-ready,
.repair-summary .status-ready_to_smoke {
  color: #9be09b;
  border-color: rgba(76, 175, 80, 0.45);
  background: rgba(76, 175, 80, 0.12);
}

.repair-actions {
  margin-bottom: 12px;
}

.repair-action-note {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: var(--ink-light);
  background: rgba(0, 0, 0, 0.16);
}

.repair-action-note small {
  color: #90caf9;
}

.action-result {
  margin-bottom: 12px;
  padding: 8px 10px;
  color: var(--gold-light);
  border: 1px solid rgba(212, 168, 67, 0.25);
  border-radius: 6px;
  background: rgba(212, 168, 67, 0.08);
  font-size: 13px;
}

.repair-empty,
.repair-error {
  padding: 22px;
  color: var(--ink-light);
  text-align: center;
  border: 1px dashed var(--border-ink);
  border-radius: 6px;
}

.repair-empty.compact {
  padding: 14px;
}

.repair-error {
  color: #ff7777;
  border-color: rgba(244, 67, 54, 0.45);
}

.repair-batches {
  display: grid;
  gap: 10px;
}

.execution-queue {
  display: grid;
  gap: 10px;
  margin-bottom: 14px;
  padding: 12px;
  border: 1px dashed var(--border-ink);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.12);
}

.longform-run-control {
  display: grid;
  gap: 10px;
  margin-bottom: 14px;
  padding: 12px;
  border: 1px solid rgba(144, 202, 249, 0.28);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.12);
}

.run-summary {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.run-summary span {
  max-width: 100%;
  padding: 4px 9px;
  overflow-wrap: anywhere;
  border: 1px solid var(--border-ink);
  border-radius: 12px;
  color: var(--ink-light);
  background: rgba(0, 0, 0, 0.16);
  font-size: 12px;
}

.execution-head {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
}

.execution-head h4 {
  margin: 0 0 4px;
  color: var(--gold-accent);
  font-size: 15px;
}

.execution-head span {
  color: var(--ink-light);
  font-size: 12px;
}

.execution-steps {
  display: grid;
  gap: 8px;
}

.execution-step {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 10px;
  align-items: center;
  padding: 10px 12px;
  border-left: 3px solid var(--border-gold);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.14);
}

.execution-step.blocked,
.execution-step.failed {
  border-left-color: #ef5350;
}

.execution-step.awaiting_confirmation,
.execution-step.waiting_for_batch {
  border-left-color: #ffc107;
}

.execution-step.completed,
.execution-step.scheduled,
.execution-step.ready {
  border-left-color: #4caf50;
}

.execution-step strong {
  display: block;
  color: var(--paper-white);
  font-size: 13px;
}

.execution-step small {
  display: block;
  margin-top: 3px;
  color: var(--ink-light);
  line-height: 1.4;
}

.execution-step > span {
  color: var(--gold-light);
  font-size: 12px;
}

.execution-controls {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
}

.confirm-llm {
  display: inline-flex;
  gap: 6px;
  align-items: center;
  color: var(--ink-light);
  font-size: 13px;
}

.confirm-llm input {
  width: 16px;
  height: 16px;
}

.repair-batch {
  border: 1px solid var(--border-ink);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.14);
}

.repair-batch summary {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  padding: 12px 14px;
  cursor: pointer;
  color: var(--paper-white);
}

.repair-batch summary span {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}

.repair-batch summary small {
  color: var(--ink-light);
  font-size: 12px;
}

.repair-items {
  display: grid;
  gap: 10px;
  padding: 0 12px 12px;
}

.repair-item {
  padding: 12px 14px;
  border-left: 3px solid var(--border-gold);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.18);
}

.repair-item.blocker {
  border-left-color: #ef5350;
}

.repair-item.warning {
  border-left-color: #ffc107;
}

.repair-item.info {
  border-left-color: #4caf50;
}

.item-title-line,
.item-footer {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}

.item-title-line {
  margin-bottom: 6px;
}

.item-title-line strong {
  color: var(--paper-white);
}

.severity-badge,
.chapter-pill {
  padding: 2px 8px;
  border-radius: 12px;
  color: var(--gold-light);
  background: rgba(212, 168, 67, 0.16);
  font-size: 12px;
}

.repair-item.blocker .severity-badge {
  color: #ff9b9b;
  background: rgba(244, 67, 54, 0.2);
}

.repair-item.warning .severity-badge {
  color: #ffc107;
  background: rgba(255, 193, 7, 0.2);
}

.chapter-pill {
  border: 1px solid rgba(212, 168, 67, 0.45);
  cursor: pointer;
}

.chapter-pill:hover {
  background: rgba(212, 168, 67, 0.24);
}

.llm-badge {
  color: #ffc107;
  border-color: rgba(255, 193, 7, 0.3);
  background: rgba(255, 193, 7, 0.1);
}

.manual-badge {
  color: #90caf9;
  border-color: rgba(144, 202, 249, 0.35);
  background: rgba(144, 202, 249, 0.1);
}

.repair-item p,
.repair-item small {
  margin: 0 0 6px;
  color: var(--ink-light);
  line-height: 1.5;
}

.repair-item p {
  color: var(--paper-white);
}

.issue-code-list {
  margin: 6px 0;
}

.issue-code-list code {
  padding: 3px 6px;
  color: var(--gold-light);
  background: rgba(0, 0, 0, 0.24);
  border-radius: 4px;
  font-size: 12px;
}

.item-footer {
  justify-content: space-between;
  margin-top: 8px;
  color: var(--ink-light);
  font-size: 12px;
}

.repair-target-link {
  color: #90caf9;
  text-decoration: none;
  font-size: 13px;
}

.repair-target-link small {
  margin-left: 5px;
  color: #ffc107;
}

.repair-target-link:hover {
  text-decoration: underline;
}

.retry-box {
  display: grid;
  gap: 8px;
  margin-top: 12px;
  padding: 12px 14px;
  border: 1px dashed var(--border-ink);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.12);
}

.retry-box div:first-child {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  color: var(--ink-light);
}

.retry-box strong {
  color: var(--paper-white);
}

.btn-small {
  padding: 7px 12px;
  font-size: 13px;
}

.cinnabar-text {
  color: var(--cinnabar);
  letter-spacing: 1px;
}

@media (max-width: 760px) {
  .repair-header,
  .execution-head,
  .execution-step,
  .repair-batch summary,
  .item-footer {
    align-items: flex-start;
    flex-direction: column;
  }
}
</style>
