<template>
  <section v-if="taskId" class="batch-review">
    <div class="batch-review-header">
      <div>
        <h4>批次复盘</h4>
        <p>{{ headerText }}</p>
      </div>
      <button
        type="button"
        :disabled="loading || isGenerating"
        @click="loadReview"
      >
        {{ loading ? "复盘中..." : "刷新复盘" }}
      </button>
    </div>

    <div v-if="errorMessage" class="review-error">{{ errorMessage }}</div>

    <div v-if="review" class="review-grid">
      <div class="review-card" :class="recommendationClass">
        <strong>扩大批次建议</strong>
        <span>{{ review.recommendation?.message || "暂无建议" }}</span>
        <span v-if="nextRun?.available" class="next-run-summary">
          下一批：第{{ nextRun.start_chapter }}-{{ nextRun.end_chapter }}章，共
          {{ nextRun.chapter_count }} 章。
        </span>
        <button
          type="button"
          class="start-next-button"
          :disabled="!canStartNextBatch"
          @click="startNextBatch"
        >
          {{ nextBatchButtonText }}
        </button>
      </div>
      <div class="review-card pipeline-card" :class="pipelineActionClass">
        <strong>批次流水线</strong>
        <span>
          当前阶段：{{ pipeline?.stage_label || "未知阶段" }}； 下一步：{{
            pipeline?.next_action?.label || "待判断"
          }}
        </span>
        <span>{{ pipeline?.next_action?.message || "暂无流水线建议" }}</span>
        <span v-if="pipeline?.phase_gate?.manual_review_every_chapters">
          阶段复核间隔：每
          {{ pipeline.phase_gate.manual_review_every_chapters }} 章
        </span>
        <button
          v-if="phaseReviewChecklist?.available"
          type="button"
          class="phase-checklist-toggle"
          @click="togglePhaseChecklist"
        >
          {{ checklistVisible ? "收起阶段复核清单" : "一键生成阶段复核清单" }}
        </button>
      </div>
      <div
        v-if="phaseReviewChecklist?.available && checklistVisible"
        class="review-card phase-checklist-card warning"
      >
        <strong>{{ phaseReviewChecklist.title || "阶段复核清单" }}</strong>
        <span>{{ phaseReviewChecklist.summary }}</span>
        <label
          v-for="item in phaseReviewChecklist.items"
          :key="item.id"
          class="phase-checklist-item"
        >
          <input
            type="checkbox"
            :checked="Boolean(completedChecklistItems[item.id])"
            @change="setChecklistItem(item.id, $event.target.checked)"
          />
          <span>
            <b>{{ item.label }}</b>
            {{ item.description }}
          </span>
        </label>
        <button
          type="button"
          class="phase-checklist-start"
          :disabled="!canStartAfterPhaseReview"
          @click="startAfterPhaseReview"
        >
          {{ phaseReviewStartButtonText }}
        </button>
      </div>
      <div class="review-card">
        <strong>章节结果</strong>
        <span>
          第{{ review.range.start_chapter }}-{{ review.range.end_chapter }}章；
          完成 {{ review.task.completed_count }}，失败
          {{ review.task.failed_count }}
        </span>
      </div>
      <div class="review-card" :class="sectionClass(review.self_check?.status)">
        <strong>自检覆盖</strong>
        <span>
          覆盖 {{ review.self_check.coverage_pct }}%；缺失
          {{ review.self_check.missing_count }}， 异常
          {{ review.self_check.invalid_count }}，低分
          {{ review.self_check.low_score_count }}
        </span>
      </div>
      <div
        class="review-card"
        :class="sectionClass(review.story_scale_quality?.status)"
      >
        <strong>分型质量</strong>
        <span>
          警告 {{ review.story_scale_quality.warning_count }}； 涉及
          {{ review.story_scale_quality.chapters_with_warnings }} 章
        </span>
      </div>
      <div
        class="review-card"
        :class="sectionClass(review.publish_compliance?.status)"
      >
        <strong>发布合规</strong>
        <span>
          分数 {{ review.publish_compliance.score }}/100；阻断
          {{ review.publish_compliance.blocker_count }}， 警告
          {{ review.publish_compliance.warning_count }}
        </span>
      </div>
    </div>
  </section>
</template>

<script setup>
import { computed, ref, watch } from "vue";
import axios from "../../utils/axios";

const props = defineProps({
  taskId: { type: String, default: "" },
  isGenerating: { type: Boolean, default: false },
  completedChapters: { type: Number, default: 0 },
  failedChapters: { type: Number, default: 0 },
});

const emit = defineEmits(["start-next-batch"]);

const review = ref(null);
const loading = ref(false);
const errorMessage = ref("");
const checklistVisible = ref(false);
const completedChecklistItems = ref({});
const phaseReviewSaving = ref(false);

const headerText = computed(() => {
  if (props.isGenerating) return "批次运行中，结束后自动生成复盘。";
  if (review.value) return "已汇总任务事件、自检覆盖、分型质量和发布合规。";
  return "批次结束后可刷新复盘。";
});

const recommendationClass = computed(() =>
  review.value?.recommendation?.expand_allowed ? "ready" : "warning",
);

const nextRun = computed(() => review.value?.next_run || null);
const pipeline = computed(() => review.value?.pipeline || null);
const phaseReviewChecklist = computed(
  () => review.value?.phase_review_checklist || null,
);

const canStartNextBatch = computed(
  () =>
    Boolean(review.value?.recommendation?.expand_allowed) &&
    pipeline.value?.next_action?.start_next_batch_allowed !== false &&
    Boolean(nextRun.value?.available) &&
    !loading.value &&
    !props.isGenerating,
);

const nextBatchButtonText = computed(() => {
  if (props.isGenerating) return "生成中不可扩大";
  if (loading.value) return "复盘加载中";
  if (!nextRun.value?.available) return "暂无可扩大批次";
  return `一键启动第${nextRun.value.start_chapter}-${nextRun.value.end_chapter}章`;
});

const pipelineActionClass = computed(() => {
  const action = pipeline.value?.next_action?.action;
  if (action === "continue_expand" || action === "target_complete")
    return "ready";
  if (action === "phase_review") return "warning";
  if (action === "pause_for_repair") return "blocked";
  return "pending";
});

const phaseReviewRequiredIds = computed(() =>
  (phaseReviewChecklist.value?.items || [])
    .filter((item) => item.required !== false)
    .map((item) => item.id),
);

const phaseReviewCompleted = computed(
  () =>
    phaseReviewRequiredIds.value.length > 0 &&
    phaseReviewRequiredIds.value.every(
      (id) => completedChecklistItems.value[id],
    ),
);

const phaseReviewStartButtonText = computed(() => {
  const run = phaseReviewChecklist.value?.next_run_after_completion;
  if (phaseReviewSaving.value) return "保存阶段复核中...";
  if (!phaseReviewCompleted.value) return "完成全部复核项后可启动";
  if (!run?.available) return "暂无可启动下一批";
  return `完成清单并启动第${run.start_chapter}-${run.end_chapter}章`;
});

const canStartAfterPhaseReview = computed(() => {
  const run = phaseReviewChecklist.value?.next_run_after_completion;
  return (
    phaseReviewCompleted.value &&
    Boolean(run?.available) &&
    !loading.value &&
    !phaseReviewSaving.value &&
    !props.isGenerating
  );
});

async function loadReview() {
  if (!props.taskId || props.isGenerating || loading.value) return;
  loading.value = true;
  errorMessage.value = "";
  try {
    const response = await axios.get(
      `/generator/batch-review/${props.taskId}`,
      {
        silent: true,
      },
    );
    review.value = response?.data?.data || response?.data || null;
    checklistVisible.value = false;
    completedChecklistItems.value = {};
  } catch (error) {
    errorMessage.value =
      error?.response?.data?.detail || error?.message || "批次复盘加载失败";
  } finally {
    loading.value = false;
  }
}

function togglePhaseChecklist() {
  checklistVisible.value = !checklistVisible.value;
}

function setChecklistItem(id, checked) {
  completedChecklistItems.value = {
    ...completedChecklistItems.value,
    [id]: checked,
  };
}

function startNextBatch() {
  if (!canStartNextBatch.value) return;
  const runConfig = { ...nextRun.value };
  const confirmed =
    typeof window !== "undefined" && typeof window.confirm === "function"
      ? window.confirm(
          `确认启动${runConfig.label || "下一批"}：第${runConfig.start_chapter}-${runConfig.end_chapter}章？\n\n启动前仍会执行 Provider/API 和本地准备检查。`,
        )
      : true;
  if (!confirmed) return;
  emit("start-next-batch", runConfig);
}

async function startAfterPhaseReview() {
  if (!canStartAfterPhaseReview.value) return;
  const previewRun = phaseReviewChecklist.value.next_run_after_completion;
  const confirmed =
    typeof window !== "undefined" && typeof window.confirm === "function"
      ? window.confirm(
          `确认已完成五类阶段复核，并启动第${previewRun.start_chapter}-${previewRun.end_chapter}章？`,
        )
      : true;
  if (!confirmed) return;
  phaseReviewSaving.value = true;
  errorMessage.value = "";
  try {
    const response = await axios.post(
      `/generator/batch-review/${props.taskId}/phase-review-complete`,
      { completed_item_ids: phaseReviewRequiredIds.value },
      { silent: true },
    );
    review.value = response?.data?.data || response?.data || review.value;
  } catch (error) {
    errorMessage.value =
      error?.response?.data?.detail || error?.message || "阶段复核保存失败";
    return;
  } finally {
    phaseReviewSaving.value = false;
  }
  const runConfig = {
    ...(review.value?.next_run ||
      phaseReviewChecklist.value.next_run_after_completion),
    phase_review_completed: true,
  };
  if (!runConfig?.available) {
    errorMessage.value = "阶段复核已保存，但后端尚未放开下一批启动。";
    return;
  }
  emit("start-next-batch", runConfig);
}

function sectionClass(status) {
  if (status === "ready") return "ready";
  if (status === "blocked" || status === "action_required") return "blocked";
  if (status === "review") return "warning";
  return "pending";
}

watch(
  () => [
    props.taskId,
    props.isGenerating,
    props.completedChapters,
    props.failedChapters,
  ],
  () => {
    if (props.taskId && !props.isGenerating) loadReview();
  },
  { immediate: true },
);
</script>

<style scoped>
.batch-review {
  margin-bottom: 16px;
  padding: 14px;
  background: rgba(0, 0, 0, 0.18);
  border: 1px solid var(--border-gold);
  border-radius: 6px;
}

.batch-review-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 14px;
}

.batch-review-header h4 {
  margin: 0 0 6px;
  color: var(--gold-accent);
  font-size: 14px;
}

.batch-review-header p,
.review-card span,
.review-error {
  margin: 0;
  color: var(--ink-light);
  font-size: 13px;
  line-height: 1.6;
}

.batch-review button {
  flex-shrink: 0;
  padding: 8px 14px;
  background: var(--bg-dark);
  border: 1px solid var(--border-gold);
  border-radius: 4px;
  color: var(--paper-white);
  cursor: pointer;
  font-family: var(--font-primary);
}

.batch-review button:hover:not(:disabled) {
  border-color: var(--gold-accent);
  color: var(--gold-light);
  background: rgba(212, 168, 67, 0.08);
}

.batch-review button:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.review-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
  margin-top: 12px;
}

.review-card {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 10px 12px;
  border-radius: 4px;
  border: 1px solid rgba(255, 255, 255, 0.14);
  background: rgba(255, 255, 255, 0.04);
}

.review-card strong {
  color: var(--paper-white);
  font-size: 13px;
}

.next-run-summary {
  color: var(--gold-light);
}

.start-next-button {
  margin-top: 6px;
  align-self: flex-start;
}

.phase-checklist-toggle,
.phase-checklist-start {
  margin-top: 6px;
  align-self: flex-start;
}

.phase-checklist-card {
  grid-column: 1 / -1;
}

.phase-checklist-item {
  display: flex;
  gap: 10px;
  align-items: flex-start;
  color: var(--ink-light);
  font-size: 13px;
  line-height: 1.6;
}

.phase-checklist-item input {
  margin-top: 4px;
}

.phase-checklist-item b {
  display: block;
  color: var(--paper-white);
}

.review-card.ready {
  background: rgba(76, 175, 80, 0.1);
  border-color: rgba(76, 175, 80, 0.35);
}

.review-card.warning {
  background: rgba(255, 193, 7, 0.08);
  border-color: rgba(255, 193, 7, 0.35);
}

.review-card.blocked {
  background: rgba(244, 67, 54, 0.1);
  border-color: rgba(244, 67, 54, 0.35);
}

.review-error {
  margin-top: 10px;
  color: #ffc107;
}

@media (max-width: 700px) {
  .batch-review-header {
    align-items: stretch;
    flex-direction: column;
  }

  .batch-review button {
    width: 100%;
  }

  .review-grid {
    grid-template-columns: 1fr;
  }
}
</style>
