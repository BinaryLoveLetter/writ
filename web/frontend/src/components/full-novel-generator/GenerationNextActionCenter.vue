<template>
  <section v-if="taskId" class="next-action-center" :class="actionClass">
    <div class="next-action-header">
      <div>
        <h4>下一步操作中心</h4>
        <p>{{ headerText }}</p>
      </div>
      <button
        type="button"
        :disabled="loading || isGenerating"
        @click="loadReview"
      >
        {{ loading ? "刷新中..." : "刷新状态" }}
      </button>
    </div>

    <div v-if="errorMessage" class="next-action-error">{{ errorMessage }}</div>

    <div class="next-action-body">
      <strong>{{ currentAction.label }}</strong>
      <p>{{ currentAction.message }}</p>
      <p v-if="currentAction.detail">{{ currentAction.detail }}</p>
      <button
        v-if="canStartNextBatch"
        type="button"
        class="primary-action"
        @click="startNextBatch"
      >
        一键启动第{{ nextRun.start_chapter }}-{{ nextRun.end_chapter }}章
      </button>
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

const headerText = computed(() => {
  if (props.isGenerating) return "批次运行中，完成后会给出下一步。";
  if (review.value) return "已根据批次复盘、流水线和阶段闸门计算主操作。";
  return "批次结束后自动判断下一步。";
});

const nextRun = computed(() => review.value?.next_run || null);

const currentAction = computed(() => {
  if (props.isGenerating) {
    return {
      kind: "running",
      label: "正在生成",
      message: "当前批次仍在运行，先等待任务完成，再判断是否扩大、复核或修复。",
    };
  }
  if (!review.value) {
    return {
      kind: "pending",
      label: "等待复盘",
      message: "尚未加载批次复盘结果，请刷新状态。",
    };
  }

  const recommendation = review.value.recommendation || {};
  const pipelineAction = review.value.pipeline?.next_action || {};
  const task = review.value.task || {};
  const checklist = review.value.phase_review_checklist || {};

  if (
    task.failed_count > 0 ||
    recommendation.action === "fix_failed_chapters" ||
    pipelineAction.action === "pause_for_repair"
  ) {
    return {
      kind: "repair",
      label: "暂停修复",
      message:
        pipelineAction.message ||
        recommendation.message ||
        "批次存在失败或阻断项，需要先修复。",
      detail: `失败章节：${task.failed_count || 0}。`,
    };
  }

  if (
    pipelineAction.action === "phase_review" ||
    checklist.status === "action_required"
  ) {
    return {
      kind: "phase_gate",
      label: "阶段闸门待处理",
      message:
        pipelineAction.message || "阶段复核清单未完成，先完成五类复核项。",
      detail: "进入下方批次复盘面板，点击“一键生成阶段复核清单”。",
    };
  }

  if (
    pipelineAction.action === "target_complete" ||
    recommendation.action === "target_complete"
  ) {
    return {
      kind: "done",
      label: "目标完成",
      message:
        pipelineAction.message || recommendation.message || "已覆盖目标章节。",
    };
  }

  if (canStartNextBatch.value) {
    return {
      kind: "ready",
      label: "下一批可启动",
      message:
        pipelineAction.message ||
        recommendation.message ||
        "后端已放行下一批。",
      detail: `下一批：第${nextRun.value.start_chapter}-${nextRun.value.end_chapter}章。`,
    };
  }

  if (recommendation.action === "manual_review_before_expand") {
    return {
      kind: "review",
      label: "人工复核",
      message: recommendation.message || "存在质量或合规警告，建议人工复核。",
    };
  }

  return {
    kind: "pending",
    label: "等待判断",
    message: recommendation.message || "暂无可执行下一步，请刷新状态。",
  };
});

const canStartNextBatch = computed(
  () =>
    Boolean(review.value?.recommendation?.expand_allowed) &&
    review.value?.pipeline?.next_action?.start_next_batch_allowed !== false &&
    Boolean(nextRun.value?.available) &&
    !loading.value &&
    !props.isGenerating,
);

const actionClass = computed(() => `action-${currentAction.value.kind}`);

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
  } catch (error) {
    errorMessage.value =
      error?.response?.data?.detail || error?.message || "下一步状态加载失败";
  } finally {
    loading.value = false;
  }
}

function startNextBatch() {
  if (!canStartNextBatch.value) return;
  const runConfig = { ...nextRun.value };
  const confirmed =
    typeof window !== "undefined" && typeof window.confirm === "function"
      ? window.confirm(
          `确认启动下一批：第${runConfig.start_chapter}-${runConfig.end_chapter}章？`,
        )
      : true;
  if (!confirmed) return;
  emit("start-next-batch", runConfig);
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
.next-action-center {
  margin-bottom: 16px;
  padding: 14px;
  border-radius: 6px;
  border: 1px solid var(--border-gold);
  background: rgba(0, 0, 0, 0.18);
}

.next-action-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 14px;
}

.next-action-header h4 {
  margin: 0 0 6px;
  color: var(--gold-accent);
  font-size: 14px;
}

.next-action-header p,
.next-action-body p,
.next-action-error {
  margin: 0;
  color: var(--ink-light);
  font-size: 13px;
  line-height: 1.6;
}

.next-action-center button {
  flex-shrink: 0;
  padding: 8px 14px;
  background: var(--bg-dark);
  border: 1px solid var(--border-gold);
  border-radius: 4px;
  color: var(--paper-white);
  cursor: pointer;
  font-family: var(--font-primary);
}

.next-action-center button:hover:not(:disabled) {
  border-color: var(--gold-accent);
  color: var(--gold-light);
  background: rgba(212, 168, 67, 0.08);
}

.next-action-center button:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.next-action-body {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-top: 12px;
  padding: 12px;
  border-radius: 4px;
  background: rgba(255, 255, 255, 0.04);
}

.next-action-body strong {
  color: var(--paper-white);
  font-size: 15px;
}

.primary-action {
  align-self: flex-start;
  margin-top: 4px;
}

.action-ready {
  background: rgba(71, 161, 111, 0.08);
  border-color: rgba(71, 161, 111, 0.32);
}

.action-phase_gate,
.action-review {
  background: rgba(212, 168, 67, 0.07);
  border-color: rgba(212, 168, 67, 0.32);
}

.action-repair {
  background: rgba(201, 64, 50, 0.08);
  border-color: rgba(201, 64, 50, 0.3);
}

.next-action-error {
  margin-top: 10px;
  color: #ffc107;
}

@media (max-width: 700px) {
  .next-action-header {
    flex-direction: column;
    align-items: stretch;
  }

  .next-action-center button {
    width: 100%;
  }
}
</style>
