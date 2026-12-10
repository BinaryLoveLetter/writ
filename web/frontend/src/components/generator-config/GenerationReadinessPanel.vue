<template>
  <div class="generation-readiness">
    <div class="readiness-header">
      <div>
        <h4>生成前一键预检</h4>
        <p>
          合并检查
          Provider/API、自检覆盖、阶段体检与起点发布合规；只在点击后执行。
        </p>
      </div>
      <button
        class="btn-preflight"
        type="button"
        :disabled="running"
        @click="$emit('run')"
      >
        {{ running ? "预检中..." : "一键预检" }}
      </button>
    </div>

    <div v-if="!readiness && !providerPreflight" class="readiness-empty">
      尚未执行生成前预检。千万字级别生产前建议先跑一次。
    </div>

    <div v-else class="readiness-grid">
      <div class="readiness-card" :class="providerClass">
        <strong>Provider/API</strong>
        <span>{{ providerLabel }}</span>
        <small v-if="providerPreflight">
          {{ providerPreflight.operator_message || "Provider 预检已完成。" }}
        </small>
        <small v-if="providerPreflight?.model">
          模型：{{ providerPreflight.model }}；延迟：{{
            Number(providerPreflight.latency_ms || 0)
          }}ms
        </small>
        <small
          v-if="
            providerPreflight?.category && providerPreflight.category !== 'ok'
          "
        >
          分类：{{ providerPreflight.category }}；{{
            providerPreflight.retryable ? "可重试" : "需处理配置或额度"
          }}
        </small>
      </div>

      <div
        class="readiness-card"
        :class="sectionClass(readiness?.self_check?.status)"
      >
        <strong>自检覆盖</strong>
        <span>{{
          readiness?.self_check?.message || "等待本地准备状态。"
        }}</span>
        <small v-if="readiness?.self_check">
          覆盖率：{{ readiness.self_check.coverage_pct }}%；缺失
          {{ readiness.self_check.missing_count }}， 异常
          {{ readiness.self_check.invalid_count }}，低分
          {{ readiness.self_check.low_score_count }}
        </small>
      </div>

      <div
        class="readiness-card"
        :class="sectionClass(readiness?.story_scale_health?.status)"
      >
        <strong>分型阶段体检</strong>
        <span>{{
          readiness?.story_scale_health?.message || "等待本地准备状态。"
        }}</span>
        <small v-if="readiness?.story_scale_health">
          {{
            readiness.story_scale_health.label ||
            readiness.story_scale_health.mode ||
            "未识别分型"
          }}；
          {{ readiness.story_scale_health.check_type || "阶段体检" }}
        </small>
      </div>

      <div
        class="readiness-card"
        :class="sectionClass(readiness?.publish_compliance?.status)"
      >
        <strong>起点发布合规</strong>
        <span>{{
          readiness?.publish_compliance?.message || "等待本地准备状态。"
        }}</span>
        <small v-if="readiness?.publish_compliance">
          分数 {{ readiness.publish_compliance.score }}/100；阻断
          {{ readiness.publish_compliance.blocker_count }}， 警告
          {{ readiness.publish_compliance.warning_count }}，起点项
          {{ readiness.publish_compliance.qidian_issue_count }}
        </small>
      </div>
    </div>

    <div v-if="readiness?.actions?.length" class="readiness-actions">
      <strong>下一步动作</strong>
      <ul>
        <li
          v-for="action in readiness.actions.slice(0, 5)"
          :key="action.type + action.label"
        >
          {{ action.label }}
          <span v-if="action.requires_live_api">需要实时 API</span>
          <span v-else-if="action.requires_llm">需要 LLM</span>
          <span v-else>本地动作</span>
        </li>
      </ul>
    </div>

    <div v-if="readiness?.run_strategy" class="readiness-strategy">
      <strong>分段开跑策略</strong>
      <p>
        {{ readiness.run_strategy.label }}；首轮试跑
        {{ readiness.run_strategy.first_run_chapters }} 章，稳定批次
        {{ readiness.run_strategy.batch_chapters }} 章，断点间隔
        {{ readiness.run_strategy.checkpoint_interval_chapters }} 章。
      </p>
      <small>
        剩余 {{ readiness.run_strategy.remaining_chapters }} 章，预计
        {{ readiness.run_strategy.estimated_batches }} 个批次；失败停止阈值
        {{ readiness.run_strategy.max_failed_chapters_before_stop }}
        章，连续失败阈值 {{ readiness.run_strategy.max_consecutive_failures }}。
      </small>
      <ul>
        <li v-for="step in readiness.run_strategy.steps" :key="step.name">
          {{ step.label }}：{{ step.chapters }} 章，{{ step.goal }}
        </li>
      </ul>
      <div
        v-if="readiness.run_strategy.executable_runs?.length"
        class="strategy-run-buttons"
      >
        <button
          v-for="run in readiness.run_strategy.executable_runs"
          :key="run.type"
          type="button"
          :disabled="running"
          @click="$emit('start-segment', run)"
        >
          {{ run.label }}：第{{ run.start_chapter }}-{{ run.end_chapter }}章
        </button>
      </div>
    </div>

    <div
      v-if="readiness?.publish_compliance?.top_issues?.length"
      class="readiness-issues"
    >
      <strong>发布合规首要风险</strong>
      <ul>
        <li
          v-for="issue in readiness.publish_compliance.top_issues"
          :key="issue.code + issue.chapter_number"
        >
          <span>{{ issue.severity }}</span>
          {{ issue.chapter_number ? `第${issue.chapter_number}章：` : ""
          }}{{ issue.message }}
        </li>
      </ul>
    </div>
  </div>
</template>

<script setup>
import { computed } from "vue";

const props = defineProps({
  readiness: { type: Object, default: null },
  readinessRunning: { type: Boolean, default: false },
  providerPreflight: { type: Object, default: null },
  providerPreflightRunning: { type: Boolean, default: false },
});

defineEmits(["run", "start-segment"]);

const running = computed(
  () => props.readinessRunning || props.providerPreflightRunning,
);
const providerClass = computed(() => {
  if (!props.providerPreflight) return "pending";
  return props.providerPreflight.success ? "ready" : "blocked";
});
const providerLabel = computed(() => {
  if (!props.providerPreflight) return "未执行实时预检";
  return props.providerPreflight.success ? "预检通过" : "预检失败";
});

function sectionClass(status) {
  if (status === "ready") return "ready";
  if (status === "blocked") return "blocked";
  if (status === "action_required" || status === "due" || status === "review")
    return "warning";
  return "pending";
}
</script>

<style scoped>
.generation-readiness {
  margin: 18px 0;
  padding: 14px;
  background: rgba(0, 0, 0, 0.18);
  border: 1px solid var(--border-gold);
  border-radius: 6px;
}

.readiness-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 14px;
}

.readiness-header h4 {
  margin: 0 0 6px;
  color: var(--gold-accent);
  font-size: 14px;
}

.readiness-header p,
.readiness-empty,
.readiness-card small {
  margin: 0;
  color: var(--ink-light);
  font-size: 13px;
  line-height: 1.6;
}

.btn-preflight {
  flex-shrink: 0;
  padding: 8px 14px;
  background: var(--bg-dark);
  border: 1px solid var(--border-gold);
  border-radius: 4px;
  color: var(--paper-white);
  cursor: pointer;
  font-family: var(--font-primary);
}

.btn-preflight:hover:not(:disabled) {
  border-color: var(--gold-accent);
  color: var(--gold-light);
  background: rgba(212, 168, 67, 0.08);
}

.btn-preflight:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.readiness-empty {
  margin-top: 12px;
  padding: 10px 12px;
  border-radius: 4px;
  background: rgba(255, 255, 255, 0.04);
}

.readiness-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
  margin-top: 12px;
}

.readiness-card {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 10px 12px;
  border-radius: 4px;
  border: 1px solid rgba(255, 255, 255, 0.14);
  font-size: 13px;
}

.readiness-card strong {
  color: var(--paper-white);
}

.readiness-card.ready {
  background: rgba(76, 175, 80, 0.1);
  border-color: rgba(76, 175, 80, 0.35);
}

.readiness-card.warning {
  background: rgba(255, 193, 7, 0.08);
  border-color: rgba(255, 193, 7, 0.35);
}

.readiness-card.blocked {
  background: rgba(244, 67, 54, 0.1);
  border-color: rgba(244, 67, 54, 0.35);
}

.readiness-card.pending {
  background: rgba(255, 255, 255, 0.04);
}

.readiness-actions,
.readiness-strategy,
.readiness-issues {
  margin-top: 12px;
  padding: 10px 12px;
  border-radius: 4px;
  background: rgba(255, 255, 255, 0.04);
  color: var(--ink-light);
  font-size: 13px;
}

.readiness-actions strong,
.readiness-strategy strong,
.readiness-issues strong {
  color: var(--gold-accent);
}

.readiness-actions ul,
.readiness-strategy ul,
.readiness-issues ul {
  margin: 8px 0 0;
  padding-left: 18px;
}

.readiness-actions li,
.readiness-strategy li,
.readiness-issues li {
  margin: 5px 0;
  line-height: 1.5;
}

.readiness-actions span,
.readiness-issues span {
  margin-left: 6px;
  color: var(--gold-light);
}

.readiness-strategy p {
  margin: 8px 0 4px;
  color: var(--paper-white);
  line-height: 1.6;
}

.readiness-strategy small {
  color: var(--ink-light);
  line-height: 1.6;
}

.strategy-run-buttons {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 10px;
}

.strategy-run-buttons button {
  padding: 7px 10px;
  background: rgba(212, 168, 67, 0.08);
  border: 1px solid var(--border-gold);
  border-radius: 4px;
  color: var(--paper-white);
  cursor: pointer;
  font-family: var(--font-primary);
}

.strategy-run-buttons button:hover:not(:disabled) {
  border-color: var(--gold-accent);
  color: var(--gold-light);
}

.strategy-run-buttons button:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

@media (max-width: 700px) {
  .readiness-header {
    align-items: stretch;
    flex-direction: column;
  }

  .btn-preflight {
    width: 100%;
  }

  .readiness-grid {
    grid-template-columns: 1fr;
  }
}
</style>
