<template>
  <section
    class="generation-timeline"
    data-testid="generation-timeline"
    aria-label="生成流程时间线"
  >
    <div class="timeline-header">
      <h4>📋 生成流程</h4>
      <span v-if="taskId" class="timeline-task-id">任务: {{ taskId }}</span>
    </div>

    <div v-if="loading && !phases.length" class="timeline-empty">加载中...</div>
    <div v-else-if="!phases.length" class="timeline-empty">暂无生成数据</div>

    <div v-else class="timeline-track" data-testid="generation-timeline-track">
      <GenerationTimelineNode
        v-for="(phase, idx) in phases"
        :key="phase.phase"
        :phase="phase"
        :is-last="idx === phases.length - 1"
      />
    </div>

    <div v-if="errorSummary" class="timeline-error">
      <span class="error-label">失败原因：</span>
      <span class="error-text">{{ errorSummary }}</span>
    </div>

    <div v-if="retryCount > 0" class="timeline-retry">
      已重试 {{ retryCount }} 次
    </div>

    <div
      v-if="storyScaleHealthCheck"
      class="timeline-health-check"
      :class="healthRiskClass"
    >
      <div class="health-title">
        <span>阶段体检建议</span>
        <strong>{{
          storyScaleHealthCheck.due_now ? "现在建议体检" : "观察中"
        }}</strong>
      </div>
      <p>
        {{ storyScaleHealthCheck.label }}：{{
          storyScaleHealthCheck.check_type
        }}； {{ storyScaleHealthCheck.cadence_label }}。
      </p>
      <p>
        当前第 {{ storyScaleHealthCheck.current_chapter }} /
        {{ storyScaleHealthCheck.total_chapters }} 章； 下一次建议体检：第
        {{ storyScaleHealthCheck.next_check_chapter }} 章。
      </p>
      <ul v-if="storyScaleHealthCheck.checklist?.length">
        <li v-for="item in storyScaleHealthCheck.checklist" :key="item">
          {{ item }}
        </li>
      </ul>
    </div>

    <div
      v-if="phaseReviewGate"
      class="timeline-phase-gate"
      :class="phaseGateClass"
    >
      <div class="phase-gate-title">
        <span>阶段闸门</span>
        <strong>{{ phaseReviewGate.label }}</strong>
      </div>
      <p>{{ phaseReviewGate.message }}</p>
      <p>
        当前批次：第 {{ phaseReviewGate.start_chapter }}-{{
          phaseReviewGate.end_chapter
        }}
        章； 复核项 {{ phaseReviewGate.completed_count || 0 }} /
        {{ phaseReviewGate.required_count || 0 }}。
      </p>
    </div>

    <div v-if="storyScaleQualityEvents.length" class="timeline-scale-risk">
      <div class="scale-risk-title">篇幅分型审稿摘要</div>
      <div
        v-for="event in storyScaleQualityEvents"
        :key="`${event.chapter_number}-${event.mode}`"
        class="scale-risk-item"
      >
        <strong>第{{ event.chapter_number }}章</strong>
        <span>{{ event.label || event.mode || "未标注分型" }}</span>
        <span>{{ event.warning_count }} 个流程风险</span>
        <ul v-if="event.issues?.length">
          <li
            v-for="issue in event.issues"
            :key="issue.type || issue.description"
          >
            {{ issue.description }}
          </li>
        </ul>
      </div>
    </div>
  </section>
</template>

<script setup>
import { computed, ref, watch, onUnmounted } from "vue";
import GenerationTimelineNode from "./generation-timeline/GenerationTimelineNode.vue";
import axios from "../utils/axios";
import { phaseOverviewStateFromResponse } from "../utils/generationTimelineView";

const props = defineProps({
  taskId: { type: String, default: "" },
  autoPoll: { type: Boolean, default: true },
});

const loading = ref(false);
const phases = ref([]);
const errorSummary = ref("");
const retryCount = ref(0);
const storyScaleQualityEvents = ref([]);
const storyScaleHealthCheck = ref(null);
const phaseReviewGate = ref(null);
let _pollTimer = null;

const healthRiskClass = computed(() => {
  const level = storyScaleHealthCheck.value?.risk_level || "low";
  return `risk-${level}`;
});

const phaseGateClass = computed(() =>
  phaseReviewGate.value?.released ? "gate-released" : "gate-pending",
);

async function fetchOverview() {
  if (!props.taskId) return;
  loading.value = true;
  try {
    const { data } = await axios.get(
      `/generator/tasks/${props.taskId}/phase-overview`,
    );
    if (data.success) {
      const overviewState = phaseOverviewStateFromResponse(data);
      phases.value = overviewState.phases;
      errorSummary.value = overviewState.errorSummary;
      retryCount.value = overviewState.retryCount;
      storyScaleQualityEvents.value = overviewState.storyScaleQualityEvents;
      storyScaleHealthCheck.value = overviewState.storyScaleHealthCheck;
      phaseReviewGate.value = overviewState.phaseReviewGate;
    }
  } catch {
    // 静默失败
  } finally {
    loading.value = false;
  }
}

function startPolling() {
  stopPolling();
  if (!props.autoPoll) return;
  fetchOverview();
  _pollTimer = setInterval(fetchOverview, 3000);
}

function stopPolling() {
  if (_pollTimer) {
    clearInterval(_pollTimer);
    _pollTimer = null;
  }
}

watch(
  () => props.taskId,
  (newId) => {
    if (newId) {
      startPolling();
    } else {
      stopPolling();
    }
  },
  { immediate: true },
);

onUnmounted(() => stopPolling());
</script>

<style scoped>
.generation-timeline {
  padding: 12px;
  margin-bottom: 16px;
  border: 1px solid var(--border-gold);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.16);
}

.timeline-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.timeline-header h4 {
  margin: 0;
  color: var(--gold-accent);
  font-size: 14px;
  letter-spacing: 1px;
}

.timeline-task-id {
  color: var(--ink-light);
  font-size: 11px;
  font-family: monospace;
}

.timeline-empty {
  padding: 16px;
  text-align: center;
  color: var(--ink-light);
  font-size: 13px;
}

.timeline-track {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.timeline-error {
  margin-top: 10px;
  padding: 8px 12px;
  background: rgba(201, 64, 50, 0.08);
  border: 1px solid rgba(201, 64, 50, 0.25);
  border-radius: 4px;
  font-size: 12px;
}

.error-label {
  color: var(--cinnabar-light);
  font-weight: 600;
}

.error-text {
  color: var(--ink-light);
  word-break: break-word;
}

.timeline-retry {
  margin-top: 6px;
  font-size: 12px;
  color: var(--gold-accent);
}

.timeline-scale-risk {
  margin-top: 10px;
  padding: 10px 12px;
  background: rgba(212, 168, 67, 0.06);
  border: 1px solid rgba(212, 168, 67, 0.25);
  border-radius: 4px;
}

.timeline-health-check {
  margin-top: 10px;
  padding: 10px 12px;
  border-radius: 4px;
  font-size: 12px;
  line-height: 1.6;
  background: rgba(71, 161, 111, 0.08);
  border: 1px solid rgba(71, 161, 111, 0.24);
}

.timeline-health-check.risk-watch,
.timeline-health-check.risk-medium {
  background: rgba(212, 168, 67, 0.06);
  border-color: rgba(212, 168, 67, 0.25);
}

.timeline-health-check.risk-high {
  background: rgba(201, 64, 50, 0.08);
  border-color: rgba(201, 64, 50, 0.26);
}

.health-title {
  display: flex;
  justify-content: space-between;
  gap: 10px;
  color: var(--gold-accent);
  font-weight: 600;
}

.health-title strong {
  color: var(--paper-white);
}

.timeline-health-check p {
  margin: 4px 0;
  color: var(--ink-light);
}

.timeline-health-check ul {
  margin: 6px 0 0 18px;
  padding: 0;
  color: var(--ink-light);
}

.timeline-phase-gate {
  margin-top: 10px;
  padding: 10px 12px;
  border-radius: 4px;
  font-size: 12px;
  line-height: 1.6;
}

.timeline-phase-gate.gate-pending {
  background: rgba(212, 168, 67, 0.06);
  border: 1px solid rgba(212, 168, 67, 0.25);
}

.timeline-phase-gate.gate-released {
  background: rgba(71, 161, 111, 0.08);
  border: 1px solid rgba(71, 161, 111, 0.24);
}

.phase-gate-title {
  display: flex;
  justify-content: space-between;
  gap: 10px;
  color: var(--gold-accent);
  font-weight: 600;
}

.phase-gate-title strong {
  color: var(--paper-white);
}

.timeline-phase-gate p {
  margin: 4px 0;
  color: var(--ink-light);
}

.scale-risk-title {
  color: var(--gold-accent);
  font-size: 12px;
  font-weight: 600;
  margin-bottom: 8px;
}

.scale-risk-item {
  display: flex;
  flex-wrap: wrap;
  gap: 6px 10px;
  color: var(--ink-light);
  font-size: 12px;
  line-height: 1.6;
}

.scale-risk-item + .scale-risk-item {
  margin-top: 8px;
  padding-top: 8px;
  border-top: 1px solid rgba(212, 168, 67, 0.18);
}

.scale-risk-item strong {
  color: var(--paper-white);
}

.scale-risk-item ul {
  flex-basis: 100%;
  margin: 2px 0 0 18px;
  padding: 0;
}
</style>
