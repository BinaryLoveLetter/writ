<template>
  <div>
    <div v-if="antiSlopResult" class="anti-slop-section">
      <h4>🧹 AI痕迹检测</h4>
      <div class="slop-score-bar">
        <span>扣分: {{ antiSlopResult.slop_score }}</span>
        <span :class="slopScoreClass">
          {{ slopScoreText }}
        </span>
      </div>
      <div
        v-for="(issue, index) in antiSlopResult.issues"
        :key="index"
        class="detailed-issue-item"
        :class="'severity-' + issue.severity"
      >
        <span class="issue-badge">{{ issue.severity }}</span>
        <span class="issue-desc">{{ issue.description }}</span>
        <div v-if="issue.evidence" class="issue-evidence">
          {{ issue.evidence }}
        </div>
        <div v-if="issue.suggestion" class="issue-suggestion">
          建议：{{ issue.suggestion }}
        </div>
      </div>
    </div>

    <div v-if="ruleAuditResult" class="rule-audit-section">
      <h4>📏 规则审查</h4>
      <div
        v-for="(issue, index) in ruleAuditResult.issues"
        :key="index"
        class="detailed-issue-item"
        :class="'severity-' + issue.severity"
      >
        <span class="issue-badge">{{ issue.severity }}</span>
        <span class="issue-desc">{{ issue.description }}</span>
        <div v-if="issue.evidence" class="issue-evidence">
          {{ issue.evidence }}
        </div>
      </div>
    </div>

    <div v-if="aiDetectResult" class="ai-detect-section">
      <h4>🎯 AI检测评分</h4>
      <div class="ai-detect-score-bar">
        <span>AI概率: {{ aiProbabilityPercent }}%</span>
        <span :class="aiProbabilityClass">
          {{ aiProbabilityText }}
        </span>
        <span class="ai-detect-provider">
          检测器: {{ aiDetectResult.provider || "内置" }}
        </span>
      </div>
      <div class="ai-detect-prob-bar">
        <div
          class="ai-detect-fill"
          :style="{ width: (aiDetectResult.ai_probability ?? 0) * 100 + '%' }"
        ></div>
      </div>
      <div v-if="aiDetectResult.is_ai" class="ai-rewrite-action">
        <button
          class="btn-gothic btn-small ai-rewrite-button"
          :disabled="aiRewriting"
          @click="$emit('ai-rewrite-chapter')"
        >
          {{ aiRewriting ? "⏳ 改写中..." : "🔄 反检测改写" }}
        </button>
      </div>
      <div v-if="aiRewriteResult" class="ai-rewrite-result">
        <div v-if="aiRewriteResult.was_rewritten" class="rewrite-success">
          ✅ 改写候选稿已生成，生成时未保存正文。
          <span v-if="aiRewriteResult.original_ai_prob != null">
            原AI概率:
            {{ (aiRewriteResult.original_ai_prob * 100).toFixed(1) }}%
          </span>
        </div>
        <div v-else class="rewrite-skipped">
          ℹ️ 无需改写，当前文本AI概率已足够低
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from "vue";

const props = defineProps({
  antiSlopResult: { type: Object, default: null },
  ruleAuditResult: { type: Object, default: null },
  aiDetectResult: { type: Object, default: null },
  aiRewriting: { type: Boolean, default: false },
  aiRewriteResult: { type: Object, default: null },
});

defineEmits(["ai-rewrite-chapter"]);

const slopScore = computed(() => props.antiSlopResult?.slop_score ?? 0);

const slopScoreClass = computed(() =>
  slopScore.value > 10
    ? "score-bad"
    : slopScore.value > 0
      ? "score-ok"
      : "score-good",
);

const slopScoreText = computed(() =>
  slopScore.value > 10 ? "较重" : slopScore.value > 0 ? "轻微" : "无",
);

const aiProbability = computed(() => props.aiDetectResult?.ai_probability ?? 0);
const aiProbabilityPercent = computed(() =>
  (aiProbability.value * 100).toFixed(1),
);

const aiProbabilityClass = computed(() =>
  aiProbability.value > 0.7
    ? "score-bad"
    : aiProbability.value > 0.4
      ? "score-ok"
      : "score-good",
);

const aiProbabilityText = computed(() =>
  aiProbability.value > 0.7
    ? "高风险"
    : aiProbability.value > 0.4
      ? "中等"
      : "低风险",
);
</script>

<style scoped>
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

.anti-slop-section,
.rule-audit-section,
.ai-detect-section {
  margin-top: 12px;
  padding-top: 8px;
  border-top: 1px solid var(--border-color, #333);
}

.anti-slop-section h4,
.rule-audit-section h4,
.ai-detect-section h4 {
  font-size: 13px;
  margin-bottom: 6px;
}

.slop-score-bar,
.ai-detect-score-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 6px 10px;
  background: var(--bg-tertiary, #1a1a1a);
  border-radius: 4px;
  margin-bottom: 8px;
  font-size: 13px;
  gap: 8px;
}

.score-good {
  color: #28a745;
}
.score-ok {
  color: #ffc107;
}
.score-bad {
  color: #dc3545;
}

.ai-detect-provider {
  font-size: 11px;
  color: var(--ink-light);
}

.ai-detect-prob-bar {
  height: 6px;
  background: var(--bg-tertiary, #1a1a1a);
  border-radius: 3px;
  overflow: hidden;
  margin-bottom: 8px;
}

.ai-detect-fill {
  height: 100%;
  border-radius: 3px;
  background: linear-gradient(90deg, #28a745, #ffc107, #dc3545);
  transition: width 0.5s ease;
}

.ai-rewrite-action {
  margin-top: 8px;
}

.ai-rewrite-button {
  border-color: #e91e63;
  font-size: 11px;
}

.ai-rewrite-result {
  margin-top: 8px;
  font-size: 12px;
}

.rewrite-success {
  color: var(--jade-light);
}

.rewrite-skipped {
  color: var(--ink-light);
}
</style>
