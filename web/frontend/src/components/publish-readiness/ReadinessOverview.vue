<template>
  <div class="readiness-overview">
    <div
      class="score-card"
      :class="{ passed: readiness.passed, failed: !readiness.passed }"
      data-testid="readiness-status"
    >
      <span class="score-number">{{ readiness.score ?? 0 }}</span>
      <span class="score-label">/100</span>
      <span class="status-badge">{{
        readiness.passed ? "已通过" : "未通过"
      }}</span>
    </div>
    <div class="summary-grid">
      <div class="summary-item">
        <span class="summary-label">完成进度</span>
        <strong>{{ formatNumber(summary.progress_pct) }}%</strong>
        <small
          >{{ summary.written_chapters || 0 }}/{{
            summary.target_chapters || 0
          }}
          章</small
        >
      </div>
      <div class="summary-item">
        <span class="summary-label">健康分</span>
        <strong>{{ formatNumber(summary.overall_health) }}</strong>
        <small>
          钩子 {{ formatNumber(summary.hook_rate) }}% / 冲突
          {{ formatNumber(summary.conflict_rate) }}%
        </small>
      </div>
      <div class="summary-item">
        <span class="summary-label">素材覆盖</span>
        <strong>{{ summary.character_count || 0 }} 人物</strong>
        <small>
          {{ summary.outline_count || 0 }} 大纲 /
          {{ summary.self_check_count || 0 }} 自检
        </small>
      </div>
      <div class="summary-item">
        <span class="summary-label">风险数量</span>
        <strong>{{ summary.blockers || 0 }} 阻断</strong>
        <small>
          {{ summary.warnings || 0 }} 警告 / 平均套路
          {{ formatNumber(summary.avg_slop_score) }}
        </small>
      </div>
    </div>
  </div>
</template>

<script setup>
import { formatNumber } from "../../utils/publishReadinessView";

defineProps({
  readiness: { type: Object, required: true },
  summary: { type: Object, required: true },
});
</script>

<style scoped>
.readiness-overview {
  display: grid;
  grid-template-columns: 180px minmax(0, 1fr);
  gap: 16px;
  margin-bottom: 16px;
}

.score-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 4px;
  min-height: 150px;
  border: 1px solid var(--border-ink);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.18);
}

.score-card.passed {
  border-color: rgba(76, 175, 80, 0.5);
}

.score-card.failed {
  border-color: rgba(244, 67, 54, 0.5);
}

.score-number {
  color: var(--gold-light);
  font-size: 42px;
  font-weight: 800;
  line-height: 1;
}

.score-label {
  color: var(--ink-light);
  font-size: 13px;
}

.status-badge {
  margin-top: 4px;
  padding: 3px 10px;
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.1);
  color: var(--paper-white);
  font-size: 12px;
}

.score-card.passed .status-badge {
  background: rgba(76, 175, 80, 0.22);
  color: #8fe28f;
}

.score-card.failed .status-badge {
  background: rgba(244, 67, 54, 0.2);
  color: #ff9b9b;
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}

.summary-item {
  padding: 12px 14px;
  border: 1px solid var(--border-ink);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.18);
}

.summary-label {
  display: block;
  color: var(--ink-light);
  font-size: 12px;
  margin-bottom: 6px;
}

.summary-item strong {
  display: block;
  color: var(--paper-white);
  font-size: 18px;
  margin-bottom: 4px;
}

.summary-item small {
  color: var(--ink-light);
  font-size: 12px;
  line-height: 1.4;
}

@media (max-width: 720px) {
  .readiness-overview,
  .summary-grid {
    grid-template-columns: 1fr;
  }
}
</style>
