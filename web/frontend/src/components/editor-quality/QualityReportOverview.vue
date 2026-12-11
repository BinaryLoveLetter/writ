<template>
  <div>
    <div v-if="qualityReport.dimensions?.length" class="dimension-grid">
      <div
        v-for="dim in qualityReport.dimensions"
        :key="dim.dimension_key"
        class="dimension-item"
      >
        <span>{{ dimensionLabel(dim.dimension_key) }}</span
        ><strong>{{ dim.score ?? "未知" }}</strong>
      </div>
    </div>
    <div class="quality-scores">
      <div class="score-item">
        <span class="score-label">自然度</span>
        <div class="score-bar">
          <div
            class="score-fill"
            :style="{ width: scoreWidth(qualityReport.ai_score) }"
          ></div>
        </div>
        <span class="score-value"
          >{{ qualityReport.ai_score ?? "未知" }}/100</span
        >
      </div>
      <div class="score-item">
        <span class="score-label">连贯性</span>
        <div class="score-bar">
          <div
            class="score-fill"
            :style="{ width: scoreWidth(qualityReport.coherence_score) }"
          ></div>
        </div>
        <span class="score-value">{{
          qualityReport.coherence_score ?? "未知"
        }}</span>
      </div>
      <div class="score-item">
        <span class="score-label">一致性</span>
        <div class="score-bar">
          <div
            class="score-fill"
            :style="{ width: scoreWidth(qualityReport.consistency_score) }"
          ></div>
        </div>
        <span class="score-value">{{
          qualityReport.consistency_score ?? "未知"
        }}</span>
      </div>
      <div class="score-item">
        <span class="score-label">综合</span>
        <div class="score-bar">
          <div
            class="score-fill overall"
            :style="{ width: scoreWidth(qualityReport.overall_score) }"
          ></div>
        </div>
        <span class="score-value">{{
          qualityReport.overall_score ?? "未知"
        }}</span>
      </div>
      <p class="score-help">
        自然度为 0–100 分，越高越自然，不是 AI 生成概率。
      </p>
    </div>

    <div class="quality-actions">
      <button
        type="button"
        class="btn-gothic btn-small"
        data-testid="quality-recheck"
        @click="$emit('recheck-quality')"
      >
        AI 质量复检
      </button>
      <button
        v-if="canRequestRevision"
        type="button"
        class="btn-gothic btn-small btn-primary"
        data-testid="quality-request-revision"
        @click="$emit('request-revision', revisionTarget)"
      >
        发起修订草稿
      </button>
    </div>

    <div v-if="qualityReport.readability" class="readability-section">
      <h4>📊 追读力</h4>
      <div class="readability-score">
        {{ qualityReport.readability.readability_score || 0 }}/100
      </div>
      <div class="readability-details">
        <span>
          钩子:
          {{ (qualityReport.readability.hook_density * 100).toFixed(0) }}%
        </span>
        <span>
          爽点:
          {{ (qualityReport.readability.cool_point_density * 100).toFixed(0) }}%
        </span>
        <span>微兑现: {{ qualityReport.readability.micro_payoff_count }}</span>
        <span>债务: {{ qualityReport.readability.debt_count }}</span>
      </div>
    </div>

    <div
      v-if="qualityReport.issues && qualityReport.issues.length"
      class="issues-section"
    >
      <h4>⚠️ 问题</h4>
      <div
        v-for="(issue, index) in qualityReport.issues"
        :key="index"
        class="issue-item"
      >
        {{ issue }}
      </div>
    </div>

    <div
      v-if="
        qualityReport.detailed_issues && qualityReport.detailed_issues.length
      "
      class="detailed-issues-section"
    >
      <h4>🔍 详细问题</h4>
      <div
        v-for="(issue, index) in qualityReport.detailed_issues"
        :key="index"
        class="detailed-issue-item"
        :class="'severity-' + issue.severity"
      >
        <span class="issue-badge">{{ issue.severity }}</span>
        <span class="issue-desc">{{ issue.description }}</span>
        <div v-if="issue.evidence" class="issue-evidence">
          证据：{{ issue.evidence }}
        </div>
        <div v-if="issue.suggestion" class="issue-suggestion">
          建议：{{ issue.suggestion }}
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from "vue";

function scoreWidth(score) {
  return `${Math.max(0, Math.min(100, Number(score) || 0))}%`;
}

function dimensionLabel(key) {
  return (
    {
      logic: "逻辑",
      character: "人物",
      continuity: "连续性",
      timeline: "时间线",
      pacing: "节奏",
      opening_ending: "开头结尾",
      style: "文风",
      publish_compliance: "发布规范",
    }[key] || key
  );
}
const props = defineProps({
  qualityReport: {
    type: Object,
    required: true,
  },
});

defineEmits(["recheck-quality", "request-revision"]);

const revisionTarget = computed(
  () =>
    props.qualityReport.revision_target || {
      chapter_number: props.qualityReport.chapter_number,
      artifact_id: props.qualityReport.artifact_id,
      dimension_keys: (props.qualityReport.dimensions || [])
        .filter((item) => item.status === "warning")
        .map((item) => item.dimension_key),
    },
);
const canRequestRevision = computed(
  () =>
    Boolean(revisionTarget.value.chapter_number) &&
    (Boolean(props.qualityReport.detailed_issues?.length) ||
      revisionTarget.value.dimension_keys?.length > 0),
);
</script>

<style scoped>
.dimension-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 6px;
  margin-bottom: 12px;
}
.dimension-item {
  display: flex;
  justify-content: space-between;
  padding: 7px 9px;
  border: 1px solid var(--border-color, #333);
  border-radius: 4px;
  font-size: 12px;
}
.quality-actions {
  display: flex;
  gap: 6px;
  margin: 0 0 12px;
}

.quality-scores {
  margin-bottom: 12px;
}

.score-item {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
  font-size: 12px;
}

.score-label {
  width: 50px;
  color: var(--text-secondary, #aaa);
}

.score-bar {
  flex: 1;
  height: 8px;
  background: var(--bg-tertiary, #1a1a1a);
  border-radius: 4px;
  overflow: hidden;
}

.score-fill {
  height: 100%;
  background: linear-gradient(90deg, #dc3545, #ffc107, #28a745);
  border-radius: 4px;
  transition: width 0.3s;
}

.score-fill.overall {
  background: linear-gradient(90deg, #8b5cf6, #d4a017);
}

.score-value {
  width: 48px;
  flex-shrink: 0;
  text-align: right;
  font-weight: bold;
  color: #d4a017;
}

.score-help {
  margin: 8px 0 0;
  font-size: 12px;
  line-height: 1.5;
  color: var(--text-secondary, #aaa);
}

.readability-section,
.issues-section,
.detailed-issues-section {
  margin-top: 12px;
  padding-top: 8px;
  border-top: 1px solid var(--border-color, #333);
}

.readability-section h4,
.issues-section h4,
.detailed-issues-section h4 {
  font-size: 13px;
  margin-bottom: 8px;
}

.readability-score {
  font-size: 24px;
  font-weight: bold;
  color: #d4a017;
  text-align: center;
  margin: 8px 0;
}

.readability-details {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 4px;
  font-size: 11px;
  color: var(--text-secondary, #aaa);
}

.issue-item {
  padding: 4px 8px;
  font-size: 12px;
  color: var(--text-secondary, #aaa);
  border-left: 2px solid #ffc107;
  margin-bottom: 4px;
}

.detailed-issue-item {
  padding: 8px;
  margin-bottom: 6px;
  border-radius: 4px;
  background: var(--bg-tertiary, #1a1a1a);
  border-left: 3px solid #ffc107;
}

.detailed-issue-item.severity-high,
.detailed-issue-item.severity-critical {
  border-left-color: #dc3545;
}

.detailed-issue-item.severity-low {
  border-left-color: #28a745;
}

.issue-badge {
  font-size: 10px;
  padding: 1px 6px;
  border-radius: 3px;
  background: rgba(255, 193, 7, 0.15);
  color: #ffc107;
  margin-right: 6px;
}

.issue-desc {
  font-size: 12px;
  color: var(--text-primary, #ddd);
}

.issue-evidence,
.issue-suggestion {
  font-size: 11px;
  color: var(--text-secondary, #aaa);
  margin-top: 4px;
}
</style>
