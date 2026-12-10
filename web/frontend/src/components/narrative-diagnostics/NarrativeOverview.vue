<template>
  <div class="narrative-overview">
    <div
      class="readiness-banner"
      :class="readiness.ready ? 'ready' : 'blocked'"
      data-testid="narrative-readiness"
    >
      <strong>{{ readinessLabel }}</strong>
      <span>{{ readiness.decision || "unknown" }}</span>
    </div>

    <div class="stats-grid" data-testid="narrative-stats">
      <div class="stat-item">
        <span>场景</span>
        <strong>{{ diagnostics.summary?.scenes || 0 }}</strong>
      </div>
      <div class="stat-item">
        <span>事件</span>
        <strong>{{ diagnostics.summary?.events || 0 }}</strong>
      </div>
      <div class="stat-item">
        <span>审计</span>
        <strong>{{ trend.audit_count || 0 }}</strong>
      </div>
      <div class="stat-item">
        <span>覆盖率</span>
        <strong>{{ percent(trend.summary?.avg_evidence_coverage) }}</strong>
      </div>
      <div class="stat-item">
        <span>Prompt tokens</span>
        <strong>{{
          promptPreview.summary?.estimated_total_tokens || 0
        }}</strong>
      </div>
      <div class="stat-item">
        <span>Prompt sections</span>
        <strong>{{ promptPreview.summary?.section_count || 0 }}</strong>
      </div>
    </div>

    <div class="guard-strip" data-testid="narrative-guards">
      <span>正文: {{ yesNo(hasContent) }}</span>
      <span>LLM 调用: {{ yesNo(hasLlmCalls) }}</span>
      <span>
        改写生成 prompt:
        {{ yesNo(promptPreview.default_generation_prompt_changed) }}
      </span>
      <span>接入生成: {{ yesNo(promptPreview.enabled_for_generation) }}</span>
    </div>
  </div>
</template>

<script setup>
import { percent, yesNo } from "../../utils/narrativeDiagnosticsView";

defineProps({
  readiness: { type: Object, required: true },
  readinessLabel: { type: String, required: true },
  diagnostics: { type: Object, required: true },
  trend: { type: Object, required: true },
  promptPreview: { type: Object, required: true },
  hasContent: { type: Boolean, default: false },
  hasLlmCalls: { type: Boolean, default: false },
});
</script>

<style scoped>
.narrative-overview {
  display: grid;
  gap: 0.75rem;
}

.readiness-banner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  border-radius: 6px;
  padding: 0.75rem;
  border: 1px solid var(--color-border, #444);
}

.readiness-banner.ready {
  border-color: rgba(80, 192, 80, 0.45);
  background: rgba(80, 192, 80, 0.08);
}

.readiness-banner.blocked {
  border-color: rgba(208, 80, 80, 0.45);
  background: rgba(208, 80, 80, 0.08);
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(110px, 1fr));
  gap: 0.55rem;
}

.stat-item {
  border: 1px solid var(--color-border, #444);
  border-radius: 6px;
  padding: 0.65rem;
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
}

.stat-item span,
.guard-strip span {
  color: var(--color-muted, #888);
  font-size: 0.75rem;
}

.stat-item strong {
  color: var(--color-text, #ddd);
  font-size: 1.05rem;
}

.guard-strip {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.guard-strip span {
  border: 1px solid var(--color-border, #444);
  border-radius: 999px;
  padding: 0.25rem 0.55rem;
}

@media (max-width: 760px) {
  .readiness-banner,
  .stats-grid {
    grid-template-columns: 1fr;
  }
}
</style>
