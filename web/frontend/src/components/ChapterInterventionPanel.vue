<template>
  <section
    class="chapter-interventions gothic-card"
    data-testid="chapter-intervention-panel"
    aria-label="章节人工干预"
  >
    <div class="intervention-header">
      <div>
        <h3 class="cinnabar-text">章节人工干预</h3>
        <p>离线汇总短章、发布问题、自检状态和可执行动作</p>
      </div>
      <button
        class="btn-gothic btn-small"
        data-testid="intervention-refresh"
        :disabled="loading"
        @click="loadInterventions"
      >
        {{ loading ? "刷新中..." : "刷新" }}
      </button>
    </div>

    <div
      v-if="loading && chapters.length === 0 && !selfCheckPlan"
      class="intervention-empty"
    >
      正在加载章节干预建议...
    </div>
    <div
      v-else-if="chapters.length === 0 && !selfCheckPlan"
      class="intervention-empty"
    >
      暂无章节，生成或新建章节后可查看干预建议。
    </div>

    <template v-else>
      <div v-if="chapters.length" class="intervention-summary">
        <div>
          <strong>{{ summary.total || 0 }}</strong
          ><span>章节</span>
        </div>
        <div>
          <strong>{{ summary.blocker || 0 }}</strong
          ><span>阻断</span>
        </div>
        <div>
          <strong>{{ summary.warning || 0 }}</strong
          ><span>待优化</span>
        </div>
        <div>
          <strong>{{ summary.ready || 0 }}</strong
          ><span>可复核</span>
        </div>
      </div>

      <div
        v-if="selfCheckPlan"
        class="self-check-plan"
        data-testid="self-check-plan"
      >
        <div class="self-check-head">
          <div>
            <h4>自检补齐计划</h4>
            <p>
              {{ selfCheckSummary.coverage_pct || 0 }}% 覆盖 ·
              {{ selfCheckSummary.missing_count || 0 }} 缺失 ·
              {{ selfCheckSummary.low_score_count || 0 }} 低分
            </p>
          </div>
          <span>{{
            selfCheckPlan.content_included ? "包含正文" : "不含正文"
          }}</span>
        </div>
        <div class="self-check-actions">
          <button
            v-for="action in selfCheckPlan.actions"
            :key="action.type"
            type="button"
            class="self-check-action"
            :data-testid="`self-check-action-${action.type}`"
            :disabled="queueLoading"
            @click="loadSelfCheckQueue(action.type)"
          >
            {{ action.label }} {{ action.count || 0 }}
            <small v-if="action.requires_llm">需 LLM</small>
          </button>
        </div>
        <div
          v-if="queuePreview"
          class="self-check-queue"
          data-testid="self-check-queue"
        >
          <div class="queue-head">
            <strong>执行队列预览</strong>
            <span
              >{{ queuePreview.summary?.total_items || 0 }} 项 · 预计
              {{ queueEstimatedLlmCalls }} 次 LLM</span
            >
          </div>
          <div class="queue-safeguard">
            当前仅预览队列，不会直接调用 LLM 或返回正文。
          </div>
          <div v-if="queuePreview.items?.length" class="queue-items">
            <button
              v-for="item in queuePreview.items"
              :key="`${item.status}-${item.chapter_number}`"
              type="button"
              class="queue-item"
              data-testid="self-check-queue-item"
              @click="openQueueItem(item)"
            >
              <strong>#{{ item.chapter_number }} {{ item.title }}</strong>
              <span
                >{{ selfCheckStatusText(item.status) }} ·
                {{ item.next_step_label }}</span
              >
            </button>
          </div>
          <button
            v-if="canExecuteQueue"
            type="button"
            class="btn-gothic btn-small btn-primary"
            data-testid="self-check-queue-execute"
            :disabled="executeLoading"
            @click="executeSelfCheckQueue"
          >
            {{
              executeLoading
                ? "\u6267\u884c\u4e2d..."
                : "\u6267\u884c\u81ea\u68c0"
            }}
          </button>
          <div
            v-if="executionResult"
            class="queue-result"
            data-testid="self-check-queue-result"
          >
            <strong>&#x6267;&#x884c;&#x7ed3;&#x679c;</strong>
            <span
              >{{ executionResult.summary?.completed_count || 0 }}
              &#x5b8c;&#x6210; /
              {{ executionResult.summary?.failed_count || 0 }} &#x5931;&#x8d25;
              /
              {{ executionResult.summary?.skipped_count || 0 }}
              &#x8df3;&#x8fc7;</span
            >
            <div
              v-if="executionResult.results?.length"
              class="queue-result-items"
            >
              <span
                v-for="item in executionResult.results"
                :key="`${item.execution_status}-${item.chapter_number}`"
              >
                #{{ item.chapter_number }}
                {{ executionStatusText(item.execution_status) }}
                {{ item.overall_rating || item.reason || "" }}
              </span>
            </div>
          </div>
          <button
            v-if="canCreateRevisionDraft"
            type="button"
            class="btn-gothic btn-small btn-primary"
            data-testid="self-check-revision-draft"
            :disabled="draftLoading"
            @click="createRevisionDraft"
          >
            {{
              draftLoading
                ? "\u751f\u6210\u4e2d..."
                : "\u751f\u6210\u4fee\u8ba2\u8349\u7a3f"
            }}
          </button>
          <button
            v-if="canExecuteRevisionBatch"
            type="button"
            class="btn-gothic btn-small btn-primary"
            data-testid="self-check-revision-batch"
            :disabled="batchLoading"
            @click="executeRevisionBatch"
          >
            {{
              batchLoading
                ? "\u6279\u91cf\u4fee\u8ba2\u4e2d..."
                : "\u6279\u91cf\u4fee\u8ba2\u4f4e\u5206\u7ae0\u8282"
            }}
          </button>
          <div
            v-if="revisionDraft"
            class="queue-result revision-draft"
            data-testid="self-check-revision-draft-result"
          >
            <strong>&#x4fee;&#x8ba2;&#x8349;&#x7a3f;</strong>
            <span
              >#{{ revisionDraft.chapter_number }} ·
              {{ revisionDraft.draft_word_count || 0 }} &#x5b57; ·
              {{
                revisionDraft.saved
                  ? "&#x5df2;&#x4fdd;&#x5b58;"
                  : "&#x672a;&#x4fdd;&#x5b58;"
              }}</span
            >
            <p>{{ revisionDraftPreview }}</p>
            <button
              v-if="canApplyRevisionDraft"
              type="button"
              class="btn-gothic btn-small btn-primary"
              data-testid="self-check-revision-apply"
              :disabled="applyLoading"
              @click="applyRevisionDraft"
            >
              {{
                applyLoading
                  ? "\u5e94\u7528\u4e2d..."
                  : "\u5e94\u7528\u8349\u7a3f\u5e76\u590d\u68c0"
              }}
            </button>
          </div>
          <div
            v-if="revisionApplyResult"
            class="queue-result revision-apply"
            data-testid="self-check-revision-apply-result"
          >
            <strong>&#x4fee;&#x8ba2;&#x7ed3;&#x679c;</strong>
            <span
              >#{{ revisionApplyResult.chapter_number }} ·
              {{ revisionApplyResult.word_count_before || 0 }} →
              {{ revisionApplyResult.word_count_after || 0 }} &#x5b57; ·
              {{ revisionApplyStatusText }}</span
            >
            <span v-if="revisionApplyResult.self_check?.overall_rating">
              &#x590d;&#x68c0;
              {{ revisionApplyResult.self_check.overall_rating }} ·
              {{ revisionApplyResult.self_check.overall_score ?? "-" }} /
              {{ revisionApplyResult.min_required_score ?? "-" }}
            </span>
            <button
              v-if="canRollbackRevision"
              type="button"
              class="btn-gothic btn-small"
              data-testid="self-check-revision-rollback"
              :disabled="rollbackLoading"
              @click="rollbackRevision"
            >
              {{
                rollbackLoading
                  ? "\u56de\u6eda\u4e2d..."
                  : "\u56de\u6eda\u672c\u6b21\u4fee\u8ba2"
              }}
            </button>
          </div>
          <div
            v-if="rollbackResult"
            class="queue-result revision-rollback"
            data-testid="self-check-revision-rollback-result"
          >
            <strong>&#x56de;&#x6eda;&#x7ed3;&#x679c;</strong>
            <span
              >#{{ rollbackResult.chapter_number }} ·
              {{
                rollbackResult.rolled_back
                  ? "&#x5df2;&#x56de;&#x6eda;"
                  : "&#x672a;&#x56de;&#x6eda;"
              }}
              ·
              {{
                rollbackResult.self_check_restored
                  ? "&#x5df2;&#x6062;&#x590d;&#x539f;&#x81ea;&#x68c0;"
                  : "&#x672a;&#x6062;&#x590d;&#x81ea;&#x68c0;"
              }}</span
            >
          </div>
          <div
            v-if="revisionBatchResult"
            class="queue-result revision-batch"
            data-testid="self-check-revision-batch-result"
          >
            <strong>&#x6279;&#x91cf;&#x4fee;&#x8ba2;&#x7ed3;&#x679c;</strong>
            <span
              >{{ executionStatusText(revisionBatchResult.status) }} &#xb7;
              {{ revisionBatchResult.summary?.completed_count || 0 }}
              &#x5b8c;&#x6210; /
              {{ revisionBatchResult.summary?.failed_count || 0 }}
              &#x5931;&#x8d25; /
              {{ revisionBatchResult.summary?.pending_count || 0 }}
              &#x5f85;&#x6267;&#x884c; &#xb7;
              {{ revisionBatchResult.summary?.llm_calls_performed || 0 }}
              LLM</span
            >
            <div class="queue-result-actions">
              <button
                v-if="canCancelRevisionBatch"
                type="button"
                class="btn-gothic btn-small"
                data-testid="self-check-revision-batch-cancel"
                :disabled="batchControlLoading"
                @click="cancelRevisionBatch"
              >
                {{
                  batchControlLoading
                    ? "\u5904\u7406\u4e2d..."
                    : "\u53d6\u6d88\u4efb\u52a1"
                }}
              </button>
              <button
                v-if="canRetryRevisionBatch"
                type="button"
                class="btn-gothic btn-small btn-primary"
                data-testid="self-check-revision-batch-retry"
                :disabled="batchControlLoading"
                @click="retryRevisionBatch"
              >
                {{
                  batchControlLoading
                    ? "\u5904\u7406\u4e2d..."
                    : "\u91cd\u8bd5\u5931\u8d25\u9879"
                }}
              </button>
              <button
                v-if="canResumeRevisionBatch"
                type="button"
                class="btn-gothic btn-small btn-primary"
                data-testid="self-check-revision-batch-resume"
                :disabled="batchControlLoading"
                @click="resumeRevisionBatch"
              >
                {{
                  batchControlLoading
                    ? "\u5904\u7406\u4e2d..."
                    : "\u6062\u590d\u4efb\u52a1"
                }}
              </button>
            </div>
            <div
              v-if="revisionBatchResult.results?.length"
              class="queue-result-items"
            >
              <span
                v-for="item in revisionBatchResult.results"
                :key="`${item.execution_status}-${item.chapter_number}`"
              >
                #{{ item.chapter_number }}
                {{ executionStatusText(item.execution_status) }}
                {{ item.overall_score_before ?? "-" }} →
                {{ item.overall_score_after ?? "-" }}
                <button
                  v-if="
                    item.revision_id &&
                    item.rollback_available &&
                    !batchRollbackResults[item.revision_id]
                  "
                  type="button"
                  class="inline-action"
                  :data-testid="`self-check-revision-batch-rollback-${item.chapter_number}`"
                  :disabled="rollbackLoading"
                  @click.stop="rollbackBatchRevision(item)"
                >
                  &#x56de;&#x6eda;
                </button>
                <small
                  v-else-if="
                    item.revision_id && batchRollbackResults[item.revision_id]
                  "
                  >&#x5df2;&#x56de;&#x6eda;</small
                >
              </span>
            </div>
          </div>
          <button
            v-if="queuePreview.summary?.first_chapter_number"
            type="button"
            class="btn-gothic btn-small"
            data-testid="self-check-queue-open-first"
            @click="openQueueItem(queuePreview.items[0])"
          >
            打开首个待处理章节
          </button>
        </div>
        <div v-if="selfCheckItems.length" class="self-check-items">
          <button
            v-for="item in selfCheckItems"
            :key="item.chapter_number"
            class="self-check-item"
            data-testid="self-check-plan-item"
            @click="$emit('open-chapter', item.chapter_number)"
          >
            <strong>#{{ item.chapter_number }} {{ item.title }}</strong>
            <span>{{ selfCheckStatusText(item.status) }}</span>
            <small>{{ item.action?.label }}</small>
          </button>
        </div>
      </div>

      <div v-if="chapters.length" class="intervention-list">
        <div
          v-for="chapter in visibleChapters"
          :key="chapter.chapter_id"
          class="intervention-row"
          :class="chapter.priority"
        >
          <div class="chapter-main">
            <div class="chapter-line">
              <span class="priority-badge">{{
                priorityText(chapter.priority)
              }}</span>
              <strong>#{{ chapter.chapter_number }} {{ chapter.title }}</strong>
            </div>
            <div class="chapter-meta">
              <span
                >{{ chapter.word_count || 0 }}/{{
                  chapter.target_words || 0
                }}
                字</span
              >
              <span>{{
                chapter.has_self_check
                  ? `自检 ${chapter.self_check_rating || "已完成"}`
                  : "未自检"
              }}</span>
              <span v-if="chapter.issue_count"
                >{{ chapter.issue_count }} 个发布问题</span
              >
            </div>
            <div v-if="chapter.issues?.length" class="issue-hints">
              <span
                v-for="issue in chapter.issues.slice(0, 2)"
                :key="`${chapter.chapter_number}-${issue.code}`"
              >
                {{ issue.code }}：{{ issue.suggestion || issue.message }}
              </span>
            </div>
          </div>

          <div class="chapter-actions">
            <button
              class="btn-gothic btn-small btn-primary"
              @click="$emit('open-chapter', chapter.chapter_number)"
            >
              编辑
            </button>
            <button
              class="btn-gothic btn-small"
              @click="$emit('run-checklist', chapter.chapter_number)"
            >
              清单
            </button>
            <button
              class="btn-gothic btn-small"
              @click="$emit('run-quality-check', chapter.chapter_number)"
            >
              审计
            </button>
          </div>
        </div>
      </div>
    </template>
  </section>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import axios from "../utils/axios";
import { showToast } from "../utils/toast";

const props = defineProps({
  novelId: { type: String, default: "" },
});

const emit = defineEmits([
  "open-chapter",
  "run-checklist",
  "run-quality-check",
]);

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
const revisionBatchPollTimer = ref(null);

const visibleChapters = computed(() =>
  [...chapters.value]
    .sort(
      (left, right) =>
        priorityRank(left.priority) - priorityRank(right.priority),
    )
    .slice(0, 8),
);
const selfCheckSummary = computed(() => selfCheckPlan.value?.summary || {});
const selfCheckItems = computed(() =>
  (selfCheckPlan.value?.chapters || [])
    .filter((item) => item.status !== "ok")
    .slice(0, 4),
);
const canExecuteQueue = computed(() =>
  Boolean(
    queuePreview.value?.summary?.estimated_llm_calls > 0 &&
    queuePreview.value?.items?.some((item) => item.llm_required_for_next_step),
  ),
);
const canCreateRevisionDraft = computed(() =>
  Boolean(
    queuePreview.value?.action_type === "revise_low_score_chapters" &&
    queuePreview.value?.items?.some((item) => item.requires_revision),
  ),
);
const canExecuteRevisionBatch = computed(() =>
  Boolean(
    queuePreview.value?.action_type === "revise_low_score_chapters" &&
    (queuePreview.value?.summary?.revision_count || 0) > 1,
  ),
);
const canApplyRevisionDraft = computed(() =>
  Boolean(
    revisionDraft.value?.draft_content &&
    revisionDraft.value?.chapter_number &&
    !revisionApplyResult.value,
  ),
);
const canRollbackRevision = computed(() =>
  Boolean(
    revisionApplyResult.value?.revision_id &&
    revisionApplyResult.value?.rollback_available &&
    !rollbackResult.value,
  ),
);
const revisionDraftPreview = computed(() => {
  const text = revisionDraft.value?.draft_content || "";
  return text.length > 180 ? `${text.slice(0, 180)}...` : text;
});
const revisionApplyStatusText = computed(() => {
  if (!revisionApplyResult.value) return "";
  if (revisionApplyResult.value.passed_after_apply)
    return "\u590d\u68c0\u901a\u8fc7";
  if (revisionApplyResult.value.self_check_status === "failed")
    return "\u590d\u68c0\u5931\u8d25";
  return "\u9700\u7ee7\u7eed\u590d\u6838";
});
const queueEstimatedLlmCalls = computed(
  () =>
    queuePreview.value?.summary?.estimated_total_llm_calls ??
    (queuePreview.value?.summary?.estimated_llm_calls || 0) +
      (queuePreview.value?.summary?.estimated_revision_llm_calls || 0),
);

function priorityRank(priority) {
  return { blocker: 0, warning: 1, ready: 2 }[priority] ?? 3;
}

function priorityText(priority) {
  return (
    { blocker: "阻断", warning: "待优化", ready: "可复核" }[priority] || "未知"
  );
}

function selfCheckStatusText(status) {
  return (
    {
      missing: "缺失自检",
      invalid: "自检异常",
      low_score: "自检低分",
      ok: "自检通过",
    }[status] || "待复核"
  );
}

function executionStatusText(status) {
  return (
    {
      pending: "\u6392\u961f\u4e2d",
      running: "\u6267\u884c\u4e2d",
      cancel_requested: "\u6b63\u5728\u53d6\u6d88",
      cancelled: "\u5df2\u53d6\u6d88",
      completed: "\u5df2\u5b8c\u6210",
      completed_with_issues: "\u5df2\u5b8c\u6210\uff0c\u6709\u5f02\u5e38",
      failed: "\u5931\u8d25",
      skipped: "\u5df2\u8df3\u8fc7",
    }[status] || "\u672a\u77e5"
  );
}

function isRevisionBatchTerminal(status) {
  return ["completed", "completed_with_issues", "failed", "cancelled"].includes(
    status,
  );
}

function revisionBatchTerminalToast(status) {
  if (status === "cancelled")
    return "\u6279\u91cf\u4fee\u8ba2\u4efb\u52a1\u5df2\u53d6\u6d88";
  if (status === "failed")
    return "\u6279\u91cf\u4fee\u8ba2\u4efb\u52a1\u5931\u8d25";
  if (status === "completed_with_issues")
    return "\u6279\u91cf\u4fee\u8ba2\u5df2\u5b8c\u6210\uff0c\u4f46\u6709\u5f02\u5e38\u9879";
  return "\u6279\u91cf\u4fee\u8ba2\u4f4e\u5206\u7ae0\u8282\u5df2\u5b8c\u6210";
}

const canCancelRevisionBatch = computed(() =>
  Boolean(
    revisionBatchResult.value?.batch_id &&
    ["pending", "running", "cancel_requested"].includes(
      revisionBatchResult.value?.status,
    ) &&
    revisionBatchResult.value?.status !== "cancel_requested",
  ),
);
const canRetryRevisionBatch = computed(() =>
  Boolean(
    revisionBatchResult.value?.batch_id &&
    isRevisionBatchTerminal(revisionBatchResult.value?.status) &&
    (revisionBatchResult.value?.summary?.failed_count || 0) > 0,
  ),
);
const canResumeRevisionBatch = computed(() =>
  Boolean(
    revisionBatchResult.value?.batch_id &&
    revisionBatchResult.value?.recoverable &&
    ["pending", "running"].includes(revisionBatchResult.value?.status),
  ),
);

function openQueueItem(item) {
  if (item?.chapter_number) {
    emit("open-chapter", item.chapter_number);
  }
}

async function loadSelfCheckQueue(actionType) {
  if (!props.novelId) return;
  queueLoading.value = true;
  executionResult.value = null;
  revisionDraft.value = null;
  revisionApplyResult.value = null;
  rollbackResult.value = null;
  revisionBatchResult.value = null;
  batchRollbackResults.value = {};
  stopRevisionBatchPolling();
  try {
    const res = await axios.get(`/chapters/self-check-queue/${props.novelId}`, {
      params: { action_type: actionType, limit: 8 },
    });
    queuePreview.value = res.data.data || res.data;
  } catch (error) {
    showToast("自检队列预览加载失败", "warning");
  } finally {
    queueLoading.value = false;
  }
}

async function createRevisionDraft() {
  if (!props.novelId || !queuePreview.value) return;
  const target =
    queuePreview.value.items?.find((item) => item.requires_revision) ||
    queuePreview.value.items?.[0];
  if (!target?.chapter_number) return;
  draftLoading.value = true;
  try {
    const res = await axios.post(
      `/chapters/self-check-queue/${props.novelId}/revision-draft`,
      {
        chapter_number: target.chapter_number,
        confirm_llm: true,
      },
    );
    revisionDraft.value = res.data.data || res.data;
    revisionApplyResult.value = null;
    rollbackResult.value = null;
    showToast(
      "\u4fee\u8ba2\u8349\u7a3f\u5df2\u751f\u6210\uff0c\u5c1a\u672a\u8986\u76d6\u6b63\u6587",
      "success",
    );
  } catch (error) {
    showToast("\u4fee\u8ba2\u8349\u7a3f\u751f\u6210\u5931\u8d25", "warning");
  } finally {
    draftLoading.value = false;
  }
}

async function applyRevisionDraft() {
  if (!props.novelId || !revisionDraft.value?.draft_content) return;
  applyLoading.value = true;
  try {
    const res = await axios.post(
      `/chapters/self-check-queue/${props.novelId}/revision-apply`,
      {
        chapter_number: revisionDraft.value.chapter_number,
        draft_content: revisionDraft.value.draft_content,
        confirm_apply: true,
        rerun_self_check: true,
        confirm_llm: true,
      },
    );
    revisionApplyResult.value = res.data.data || res.data;
    rollbackResult.value = null;
    await refreshInterventionData();
    showToast(
      "\u4fee\u8ba2\u8349\u7a3f\u5df2\u5e94\u7528\uff0c\u5df2\u4fdd\u7559\u56de\u6eda\u5feb\u7167",
      "success",
    );
  } catch (error) {
    showToast("\u4fee\u8ba2\u8349\u7a3f\u5e94\u7528\u5931\u8d25", "warning");
  } finally {
    applyLoading.value = false;
  }
}

async function rollbackRevision() {
  if (!revisionApplyResult.value?.revision_id) return;
  rollbackLoading.value = true;
  try {
    const res = await axios.post(
      `/chapters/revisions/${revisionApplyResult.value.revision_id}/rollback`,
      {
        confirm_rollback: true,
      },
    );
    rollbackResult.value = res.data.data || res.data;
    await refreshInterventionData();
    showToast("\u672c\u6b21\u4fee\u8ba2\u5df2\u56de\u6eda", "success");
  } catch (error) {
    showToast("\u4fee\u8ba2\u56de\u6eda\u5931\u8d25", "warning");
  } finally {
    rollbackLoading.value = false;
  }
}

async function executeRevisionBatch() {
  if (!props.novelId || !queuePreview.value) return;
  const limit = Math.min(
    queuePreview.value.summary?.revision_count ||
      queuePreview.value.items?.length ||
      1,
    5,
  );
  batchLoading.value = true;
  stopRevisionBatchPolling();
  try {
    const res = await axios.post(
      `/chapters/self-check-queue/${props.novelId}/revision-batch/start`,
      {
        limit,
        confirm_llm: true,
        max_llm_calls: limit * 2,
        auto_apply: true,
        rerun_self_check: true,
      },
    );
    revisionBatchResult.value = res.data.data || res.data;
    batchRollbackResults.value = {};
    showToast(
      "\u6279\u91cf\u4fee\u8ba2\u4efb\u52a1\u5df2\u542f\u52a8",
      "success",
    );
    if (isRevisionBatchTerminal(revisionBatchResult.value?.status)) {
      batchLoading.value = false;
      await refreshInterventionData();
      showToast(
        revisionBatchTerminalToast(revisionBatchResult.value?.status),
        "success",
      );
    } else {
      scheduleRevisionBatchPolling();
    }
  } catch (error) {
    showToast(
      "\u6279\u91cf\u4fee\u8ba2\u4f4e\u5206\u7ae0\u8282\u5931\u8d25",
      "warning",
    );
    batchLoading.value = false;
  }
}

async function loadRevisionBatchStatus() {
  const batchId = revisionBatchResult.value?.batch_id;
  if (!batchId) return;
  try {
    const res = await axios.get(`/chapters/revision-batches/${batchId}`);
    revisionBatchResult.value = res.data.data || res.data;
    if (isRevisionBatchTerminal(revisionBatchResult.value?.status)) {
      stopRevisionBatchPolling();
      batchLoading.value = false;
      await refreshInterventionData();
      showToast(
        revisionBatchTerminalToast(revisionBatchResult.value?.status),
        "success",
      );
      return;
    }
    scheduleRevisionBatchPolling();
  } catch (error) {
    stopRevisionBatchPolling();
    batchLoading.value = false;
    showToast(
      "\u6279\u91cf\u4fee\u8ba2\u72b6\u6001\u5237\u65b0\u5931\u8d25",
      "warning",
    );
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
    revisionBatchResult.value = res.data.data || res.data;
    if (isRevisionBatchTerminal(revisionBatchResult.value?.status)) {
      batchLoading.value = false;
      await refreshInterventionData();
      showToast(
        revisionBatchTerminalToast(revisionBatchResult.value?.status),
        "success",
      );
    } else {
      batchLoading.value = true;
      scheduleRevisionBatchPolling();
      showToast(
        "\u5df2\u8bf7\u6c42\u53d6\u6d88\u6279\u91cf\u4fee\u8ba2\u4efb\u52a1",
        "success",
      );
    }
  } catch (error) {
    showToast(
      "\u53d6\u6d88\u6279\u91cf\u4fee\u8ba2\u4efb\u52a1\u5931\u8d25",
      "warning",
    );
  } finally {
    batchControlLoading.value = false;
  }
}

async function retryRevisionBatch() {
  const batchId = revisionBatchResult.value?.batch_id;
  if (!batchId) return;
  batchControlLoading.value = true;
  batchLoading.value = true;
  stopRevisionBatchPolling();
  try {
    const res = await axios.post(
      `/chapters/revision-batches/${batchId}/retry-failed`,
    );
    revisionBatchResult.value = res.data.data || res.data;
    showToast(
      "\u5df2\u91cd\u8bd5\u6279\u91cf\u4fee\u8ba2\u5931\u8d25\u9879",
      "success",
    );
    scheduleRevisionBatchPolling();
  } catch (error) {
    batchLoading.value = false;
    showToast(
      "\u91cd\u8bd5\u6279\u91cf\u4fee\u8ba2\u5931\u8d25\u9879\u5931\u8d25",
      "warning",
    );
  } finally {
    batchControlLoading.value = false;
  }
}

async function resumeRevisionBatch() {
  const batchId = revisionBatchResult.value?.batch_id;
  if (!batchId) return;
  batchControlLoading.value = true;
  batchLoading.value = true;
  stopRevisionBatchPolling();
  try {
    const res = await axios.post(
      `/chapters/revision-batches/${batchId}/resume`,
      {
        confirm_resume: true,
      },
    );
    revisionBatchResult.value = res.data.data || res.data;
    showToast(
      "\u5df2\u6062\u590d\u6279\u91cf\u4fee\u8ba2\u4efb\u52a1",
      "success",
    );
    scheduleRevisionBatchPolling();
  } catch (error) {
    batchLoading.value = false;
    showToast(
      "\u6062\u590d\u6279\u91cf\u4fee\u8ba2\u4efb\u52a1\u5931\u8d25",
      "warning",
    );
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
    const res = await axios.post(
      `/chapters/revisions/${item.revision_id}/rollback`,
      {
        confirm_rollback: true,
      },
    );
    batchRollbackResults.value = {
      ...batchRollbackResults.value,
      [item.revision_id]: res.data.data || res.data,
    };
    await refreshInterventionData();
    showToast("\u6279\u91cf\u4fee\u8ba2\u9879\u5df2\u56de\u6eda", "success");
  } catch (error) {
    showToast(
      "\u6279\u91cf\u4fee\u8ba2\u9879\u56de\u6eda\u5931\u8d25",
      "warning",
    );
  } finally {
    rollbackLoading.value = false;
  }
}

async function executeSelfCheckQueue() {
  if (!props.novelId || !queuePreview.value) return;
  executeLoading.value = true;
  try {
    const res = await axios.post(
      `/chapters/self-check-queue/${props.novelId}/execute`,
      {
        action_type: queuePreview.value.action_type || "all",
        limit: queuePreview.value.summary?.total_items || 5,
        confirm_llm: true,
        max_llm_calls: queuePreview.value.summary?.estimated_llm_calls || 1,
      },
    );
    executionResult.value = res.data.data || res.data;
    await loadInterventions();
    showToast("\u81ea\u68c0\u961f\u5217\u6267\u884c\u5b8c\u6210", "success");
  } catch (error) {
    showToast("\u81ea\u68c0\u961f\u5217\u6267\u884c\u5931\u8d25", "warning");
  } finally {
    executeLoading.value = false;
  }
}

async function loadInterventions() {
  if (!props.novelId) return;
  loading.value = true;
  try {
    const [interventionRes, selfCheckRes] = await Promise.all([
      axios.get(`/chapters/interventions/${props.novelId}`),
      axios.get(`/chapters/self-check-plan/${props.novelId}`),
    ]);
    const data = interventionRes.data.data || interventionRes.data;
    summary.value = data.summary || {};
    chapters.value = data.chapters || [];
    selfCheckPlan.value = selfCheckRes.data.data || selfCheckRes.data;
    restoreLatestRevisionBatch();
  } catch (error) {
    showToast("章节干预建议加载失败", "warning");
  } finally {
    loading.value = false;
  }
}

async function refreshInterventionData() {
  if (!props.novelId) return;
  try {
    const [interventionRes, selfCheckRes] = await Promise.all([
      axios.get(`/chapters/interventions/${props.novelId}`),
      axios.get(`/chapters/self-check-plan/${props.novelId}`),
    ]);
    const data = interventionRes.data.data || interventionRes.data;
    summary.value = data.summary || {};
    chapters.value = data.chapters || [];
    selfCheckPlan.value = selfCheckRes.data.data || selfCheckRes.data;
    restoreLatestRevisionBatch();
  } catch (error) {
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
  queuePreview.value = queuePreview.value || {
    action_type: "revise_low_score_chapters",
    summary: {
      total_items: revisionBatchResult.value?.summary?.total_items || 0,
      estimated_total_llm_calls:
        revisionBatchResult.value?.summary?.estimated_llm_calls || 0,
    },
    items: [],
  };
  if (!isRevisionBatchTerminal(revisionBatchResult.value?.status)) {
    batchLoading.value = true;
    scheduleRevisionBatchPolling();
  }
}

watch(
  () => props.novelId,
  () => {
    summary.value = {};
    chapters.value = [];
    selfCheckPlan.value = null;
    queuePreview.value = null;
    executionResult.value = null;
    revisionDraft.value = null;
    revisionApplyResult.value = null;
    rollbackResult.value = null;
    revisionBatchResult.value = null;
    batchRollbackResults.value = {};
    stopRevisionBatchPolling();
    loadInterventions();
  },
);

onMounted(() => {
  loadInterventions();
});

onBeforeUnmount(() => {
  stopRevisionBatchPolling();
});
</script>

<style scoped>
.chapter-interventions {
  margin: 20px 0;
  padding: 22px;
}
.intervention-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  margin-bottom: 16px;
}
.intervention-header h3 {
  margin: 0 0 4px 0;
  font-size: 18px;
}
.intervention-header p {
  margin: 0;
  color: var(--ink-light);
  font-size: 13px;
}
.intervention-empty {
  padding: 22px;
  color: var(--ink-light);
  border: 1px dashed var(--border-ink);
  border-radius: 6px;
  text-align: center;
}
.intervention-summary {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 10px;
  margin-bottom: 14px;
}
.intervention-summary div {
  display: grid;
  gap: 4px;
  text-align: center;
  padding: 10px;
  border: 1px solid var(--border-ink);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.16);
}
.intervention-summary strong {
  color: var(--gold-light);
  font-size: 22px;
}
.intervention-summary span {
  color: var(--ink-light);
  font-size: 12px;
}
.self-check-plan {
  display: grid;
  gap: 10px;
  margin-bottom: 14px;
  padding: 12px;
  border: 1px solid var(--border-ink);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.14);
}
.self-check-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
}
.self-check-head h4 {
  margin: 0 0 4px 0;
  color: var(--gold-light);
  font-size: 14px;
}
.self-check-head p {
  margin: 0;
  color: var(--ink-light);
  font-size: 12px;
}
.self-check-head > span {
  color: var(--ink-light);
  font-size: 12px;
}
.self-check-actions,
.self-check-items {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.self-check-action {
  padding: 5px 8px;
  border: 1px solid var(--border-ink);
  border-radius: 12px;
  color: var(--gold-light);
  font-size: 12px;
  background: rgba(0, 0, 0, 0.16);
  cursor: pointer;
}
.self-check-action:hover {
  border-color: var(--border-gold);
  background: rgba(212, 168, 67, 0.12);
}
.self-check-action:disabled {
  opacity: 0.6;
  cursor: wait;
}
.self-check-action small {
  margin-left: 4px;
  color: #ffc107;
}
.self-check-queue {
  display: grid;
  gap: 8px;
  padding: 10px;
  border: 1px dashed var(--border-ink);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.12);
}
.queue-head {
  display: flex;
  justify-content: space-between;
  gap: 10px;
  color: var(--gold-light);
  font-size: 13px;
}
.queue-head span,
.queue-safeguard {
  color: var(--ink-light);
  font-size: 12px;
}
.queue-items {
  display: grid;
  gap: 6px;
}
.queue-result {
  display: grid;
  gap: 5px;
  padding: 8px 10px;
  border: 1px solid rgba(76, 175, 80, 0.45);
  border-radius: 6px;
  color: var(--paper-white);
  background: rgba(76, 175, 80, 0.12);
  font-size: 12px;
}
.queue-result span {
  color: var(--ink-light);
}
.queue-result-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
.queue-result-items {
  display: grid;
  gap: 3px;
}
.queue-result-items > span {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
}
.inline-action {
  padding: 2px 6px;
  border: 1px solid var(--border-ink);
  border-radius: 4px;
  color: var(--gold-light);
  background: rgba(0, 0, 0, 0.18);
  cursor: pointer;
  font-size: 12px;
}
.inline-action:disabled {
  opacity: 0.6;
  cursor: wait;
}
.queue-item {
  display: grid;
  gap: 3px;
  padding: 7px 9px;
  text-align: left;
  border: 1px solid var(--border-ink);
  border-radius: 6px;
  color: var(--paper-white);
  background: rgba(0, 0, 0, 0.16);
  cursor: pointer;
}
.queue-item span {
  color: var(--ink-light);
  font-size: 12px;
}
.self-check-item {
  display: grid;
  min-width: 190px;
  gap: 3px;
  padding: 8px 10px;
  text-align: left;
  border: 1px solid var(--border-ink);
  border-radius: 6px;
  color: var(--paper-white);
  background: rgba(0, 0, 0, 0.16);
  cursor: pointer;
}
.self-check-item span {
  color: #ffc107;
  font-size: 12px;
}
.self-check-item small {
  color: var(--ink-light);
  font-size: 12px;
}
.intervention-list {
  display: grid;
  gap: 10px;
}
.intervention-row {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 14px;
  padding: 13px 14px;
  border-left: 3px solid var(--border-gold);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.18);
}
.intervention-row.blocker {
  border-left-color: #ef5350;
}
.intervention-row.warning {
  border-left-color: #ffc107;
}
.intervention-row.ready {
  border-left-color: #4caf50;
}
.chapter-line {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}
.chapter-line strong {
  color: var(--paper-white);
}
.priority-badge {
  padding: 2px 8px;
  border-radius: 12px;
  color: var(--gold-light);
  background: rgba(212, 168, 67, 0.16);
  font-size: 12px;
}
.chapter-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  color: var(--ink-light);
  font-size: 13px;
}
.issue-hints {
  display: grid;
  gap: 4px;
  margin-top: 8px;
  color: #ffc107;
  font-size: 12px;
  line-height: 1.5;
}
.chapter-actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 8px;
}
.btn-small {
  padding: 7px 12px;
  font-size: 13px;
}
.btn-primary {
  background: linear-gradient(135deg, var(--cinnabar-dark), var(--cinnabar));
  border-color: var(--cinnabar);
}
.cinnabar-text {
  color: var(--cinnabar);
  letter-spacing: 1px;
}

@media (max-width: 760px) {
  .intervention-header,
  .intervention-row {
    grid-template-columns: 1fr;
    align-items: flex-start;
  }
  .intervention-summary {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .chapter-actions {
    justify-content: flex-start;
  }
}
</style>
