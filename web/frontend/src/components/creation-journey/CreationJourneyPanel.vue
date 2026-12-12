<template>
  <section class="creation-journey gothic-card" data-testid="creation-journey">
    <div class="journey-header">
      <div>
        <h3>创作进度</h3>
        <p>点击“下一步”进入对应页面；完成操作后，系统会自动更新状态。</p>
      </div>
      <span class="journey-count">{{ completedCount }}/{{ steps.length }}</span>
    </div>

    <div v-if="blockedReason" class="journey-alert">{{ blockedReason }}</div>

    <div class="journey-actions">
      <button
        v-if="primaryAction && !loading"
        class="btn-gothic btn-primary journey-primary journey-next"
        data-testid="creation-journey-primary"
        :disabled="aiPreparing"
        @click="runPrimary"
      >
        下一步：{{ primaryAction.label }}
        <span>→</span>
      </button>
      <button
        class="btn-gothic journey-ai"
        data-testid="creation-journey-ai-prepare"
        :disabled="loading || aiPreparing"
        @click="runAiPrepare"
      >
        {{ aiPreparing ? "AI 构思中..." : "AI 构思并补齐" }}
      </button>
    </div>

    <StoryBlueprintPreview
      v-if="blueprintPreview"
      :preview="blueprintPreview"
      :applying="applyingBlueprint"
      @apply="applyAiBlueprint"
      @discard="discardAiBlueprint"
    />

    <div v-if="loading" class="journey-empty">正在计算创作进度...</div>
    <div v-else-if="steps.length === 0" class="journey-empty">
      暂无创作步骤。
    </div>
    <ol v-else class="journey-steps">
      <li
        v-for="step in steps"
        :key="step.key"
        class="journey-step"
        :class="step.status"
      >
        <span class="step-marker">{{
          step.status === "complete"
            ? "✓"
            : step.status === "skipped"
              ? "–"
              : step.status === "blocked"
                ? "!"
                : "○"
        }}</span>
        <div class="step-body">
          <div class="step-title">
            <strong>{{ step.label }}</strong>
            <span class="step-status">{{ statusLabel(step.status) }}</span>
          </div>
          <p>{{ step.description }}</p>
        </div>
      </li>
    </ol>
  </section>
</template>

<script setup>
import { computed, onMounted, ref, watch } from "vue";
import axios from "../../utils/axios";
import { showToast } from "../../utils/toast";
import StoryBlueprintPreview from "./StoryBlueprintPreview.vue";
import {
  normalizeWorkflowPayload,
  workflowCompletion,
  workflowStatusLabel,
} from "../../utils/creationJourneyView";

const AI_BLUEPRINT_REQUEST_TIMEOUT_MS = 300000;

const props = defineProps({
  novelId: { type: [String, Number], default: "" },
});

const emit = defineEmits(["run-action", "ai-prepared"]);

const workflow = ref(normalizeWorkflowPayload(null));
const loading = ref(false);
const aiPreparing = ref(false);
const applyingBlueprint = ref(false);
const blueprintPreview = ref(null);

const steps = computed(() => workflow.value.steps);
const primaryAction = computed(() => workflow.value.primaryAction);
const blockedReason = computed(() => workflow.value.blockedReason);
const completedCount = computed(
  () => workflowCompletion(workflow.value).completed,
);

function statusLabel(status) {
  return workflowStatusLabel(status);
}

function runPrimary() {
  if (primaryAction.value) emit("run-action", primaryAction.value);
}

async function runAiPrepare() {
  if (!props.novelId || aiPreparing.value) return;
  aiPreparing.value = true;
  try {
    const response = await axios.post(
      "/generator/story-blueprint/preview",
      {
        novel_id: props.novelId,
        confirm_llm: true,
        max_chapter_outlines: 20,
      },
      {
        timeout: AI_BLUEPRINT_REQUEST_TIMEOUT_MS,
        silent: true,
      },
    );
    blueprintPreview.value = response.data?.data || null;
    showToast("AI 构思草稿已生成，请检查后确认应用", "success");
  } catch (error) {
    const detail = error.response?.data?.detail;
    const message =
      error.code === "ECONNABORTED"
        ? "AI 构思等待超时，请稍后重试；连续点击不会加快生成"
        : error.request && !error.response
          ? "无法连接本地后端或 AI 服务，请确认服务已启动"
          : detail || "AI 构思失败，请重试";
    showToast(message, "error");
  } finally {
    aiPreparing.value = false;
  }
}

async function applyAiBlueprint() {
  if (!props.novelId || !blueprintPreview.value?.blueprint) return;
  applyingBlueprint.value = true;
  try {
    const response = await axios.post(
      "/generator/story-blueprint/apply",
      {
        novel_id: props.novelId,
        blueprint: blueprintPreview.value.blueprint,
        confirm_apply: true,
      },
      {
        timeout: AI_BLUEPRINT_REQUEST_TIMEOUT_MS,
        silent: true,
      },
    );
    emit("ai-prepared", response.data?.data || {});
    showToast("AI 构思已应用到作品", "success");
    blueprintPreview.value = null;
    await loadWorkflow();
  } catch (error) {
    const message =
      error.code === "ECONNABORTED"
        ? "应用 AI 构思超时，请刷新页面确认是否已保存"
        : error.response?.data?.detail || "应用 AI 构思失败";
    showToast(message, "error");
  } finally {
    applyingBlueprint.value = false;
  }
}

function discardAiBlueprint() {
  blueprintPreview.value = null;
  showToast("已放弃 AI 构思草稿", "info");
}

async function loadWorkflow() {
  if (!props.novelId) return;
  loading.value = true;
  try {
    const response = await axios.get(`/novels/${props.novelId}/workflow`, {
      silent: true,
    });
    workflow.value = normalizeWorkflowPayload(response.data);
  } catch {
    workflow.value = normalizeWorkflowPayload(null);
  } finally {
    loading.value = false;
  }
}

watch(() => props.novelId, loadWorkflow);
onMounted(loadWorkflow);
</script>

<style scoped>
.creation-journey {
  margin-bottom: 18px;
  padding: 20px;
}
.journey-header {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: start;
  margin-bottom: 14px;
}
.journey-header h3 {
  margin: 0 0 4px;
  color: var(--cinnabar);
}
.journey-header p,
.journey-step p {
  margin: 0;
  color: var(--ink-light);
  line-height: 1.55;
}
.journey-count {
  color: var(--gold-light);
  font-weight: 700;
}
.journey-actions {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 8px;
  margin-bottom: 12px;
}
.journey-next {
  margin-bottom: 0;
}
.journey-ai {
  white-space: nowrap;
}
.journey-alert {
  margin-bottom: 12px;
  padding: 10px 12px;
  color: #ffd7d7;
  border: 1px solid rgba(239, 83, 80, 0.45);
  background: rgba(239, 83, 80, 0.12);
  border-radius: 6px;
}
.journey-steps {
  display: grid;
  gap: 8px;
  margin: 0 0 16px;
  padding: 0;
  list-style: none;
}
.journey-step {
  display: grid;
  grid-template-columns: 28px minmax(0, 1fr);
  gap: 10px;
  padding: 10px 12px;
  border: 1px solid var(--border-ink);
  border-radius: 6px;
}
.journey-step.complete {
  border-color: rgba(76, 175, 80, 0.45);
}
.journey-step.blocked {
  border-color: rgba(239, 83, 80, 0.55);
}
.step-marker {
  display: grid;
  place-items: center;
  width: 24px;
  height: 24px;
  border: 1px solid var(--border-gold);
  border-radius: 50%;
  color: var(--gold-light);
}
.step-title {
  display: flex;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 3px;
}
.step-status {
  color: var(--gold-light);
  font-size: 12px;
  white-space: nowrap;
}
.journey-primary {
  width: 100%;
  display: flex;
  justify-content: space-between;
}
</style>
