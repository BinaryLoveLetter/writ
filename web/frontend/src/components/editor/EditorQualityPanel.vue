<template>
  <div class="ai-quality-report">
    <div v-if="qualityLoading" class="ref-loading">⏳ 加载质量报告...</div>
    <div
      v-else-if="
        qualityReport ||
        antiSlopResult ||
        ruleAuditResult ||
        aiDetectResult ||
        aiRewriteResult
      "
      class="quality-content"
    >
      <QualityReportOverview
        v-if="qualityReport"
        :quality-report="qualityReport"
        @recheck-quality="$emit('recheck-quality')"
        @request-revision="$emit('request-revision', $event)"
      />

      <QualityDetectionPanel
        :anti-slop-result="antiSlopResult"
        :rule-audit-result="ruleAuditResult"
        :ai-detect-result="aiDetectResult"
        :ai-rewriting="aiRewriting"
        :ai-rewrite-result="aiRewriteResult"
        @ai-rewrite-chapter="$emit('ai-rewrite-chapter')"
      />

      <QualityCostReport
        :cost-report="costReport"
        @load-cost-report="$emit('load-cost-report')"
      />
    </div>
    <div v-else class="ref-empty">运行一致性检查后查看质量报告</div>

    <WritingChecklistPanel
      :writing-checklist="writingChecklist"
      :checklist-report="checklistReport"
      @generate-checklist="$emit('generate-checklist')"
      @check-checklist="$emit('check-checklist')"
    />
  </div>
</template>

<script setup>
import QualityDetectionPanel from "../editor-quality/QualityDetectionPanel.vue";
import QualityCostReport from "../editor-quality/QualityCostReport.vue";
import QualityReportOverview from "../editor-quality/QualityReportOverview.vue";
import WritingChecklistPanel from "../editor-quality/WritingChecklistPanel.vue";

defineProps({
  qualityLoading: { type: Boolean, default: false },
  qualityReport: { type: Object, default: null },
  antiSlopResult: { type: Object, default: null },
  ruleAuditResult: { type: Object, default: null },
  aiDetectResult: { type: Object, default: null },
  aiRewriting: { type: Boolean, default: false },
  aiRewriteResult: { type: Object, default: null },
  costReport: { type: Object, default: null },
  writingChecklist: { type: Array, required: true },
  checklistReport: { type: Object, default: null },
});

defineEmits([
  "ai-rewrite-chapter",
  "load-cost-report",
  "generate-checklist",
  "check-checklist",
  "recheck-quality",
  "request-revision",
]);
</script>

<style scoped>
.ai-quality-report {
  max-height: 400px;
  overflow-y: auto;
}

.ref-loading,
.ref-empty {
  text-align: center;
  padding: 12px;
  color: var(--ink-light);
  font-size: 12px;
}
</style>
