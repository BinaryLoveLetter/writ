<template>
  <section
    class="narrative-diagnostics gothic-card"
    aria-label="Narrative OS diagnostics"
  >
    <div class="diagnostics-header">
      <div>
        <h3 class="cinnabar-text">叙事上下文诊断</h3>
        <p>
          只读汇总 Narrative OS 证据、审计趋势、上下文门槛和 prompt 预览元数据。
        </p>
      </div>
      <button
        class="btn-gothic btn-small"
        :disabled="loading"
        data-testid="narrative-refresh"
        @click="loadDiagnostics"
      >
        {{ loading ? "加载中..." : "刷新" }}
      </button>
    </div>

    <div v-if="loading && !loaded" class="diagnostics-empty">
      正在加载叙事诊断...
    </div>
    <div v-else-if="errorMessage" class="diagnostics-error">
      {{ errorMessage }}
    </div>

    <template v-if="loaded">
      <NarrativeOverview
        :readiness="readiness"
        :readiness-label="readinessLabel"
        :diagnostics="diagnostics"
        :trend="trend"
        :prompt-preview="promptPreview"
        :has-content="hasContent"
        :has-llm-calls="hasLlmCalls"
      />

      <GoNoGoPanel
        :ready="goNoGoReady"
        :title="goNoGoTitle"
        :latest-snapshot="latestSnapshot"
        :saving="snapshotSaving"
        :exporting="exportingSnapshot"
        :message="snapshotMessage"
        :items="goNoGoItems"
        @save="saveGoNoGoSnapshot"
        @export="exportSnapshot"
      />

      <ShadowPromptPanel
        :latest="shadowPromptLatest"
        :trend="shadowPromptTrend"
        :checklist="shadowPromptChecklist"
        :ratio="shadowPromptRatio"
        :running="shadowPromptRunning"
        :exporting="shadowPromptExporting"
        :message="shadowPromptMessage"
        @run="runShadowPromptAudit"
        @export="exportShadowPromptAudit"
      />

      <NarrativeDrillPanel
        v-model:start-chapter="drillStartChapter"
        v-model:end-chapter="drillEndChapter"
        v-model:evidence-limit="drillEvidenceLimit"
        :running="drillRunning"
        :can-run="canRunDrill"
        :validation-message="drillValidationMessage"
        :error-message="drillErrorMessage"
        :result="drillResult"
        @run="runDrill"
      />

      <NarrativeIssueList :items="blockerItems" variant="blocker" />
      <NarrativeIssueList :items="warningItems" variant="warning" />
      <NarrativePromptSections :sections="promptPreview.sections || []" />
    </template>
  </section>
</template>

<script setup>
import { toRef } from "vue";
import { useNarrativeDiagnostics } from "../composables/useNarrativeDiagnostics";
import GoNoGoPanel from "./narrative-diagnostics/GoNoGoPanel.vue";
import NarrativeDrillPanel from "./narrative-diagnostics/NarrativeDrillPanel.vue";
import NarrativeIssueList from "./narrative-diagnostics/NarrativeIssueList.vue";
import NarrativeOverview from "./narrative-diagnostics/NarrativeOverview.vue";
import NarrativePromptSections from "./narrative-diagnostics/NarrativePromptSections.vue";
import ShadowPromptPanel from "./narrative-diagnostics/ShadowPromptPanel.vue";

const props = defineProps({
  novelId: {
    type: String,
    required: true,
  },
});

const {
  loading,
  loaded,
  drillRunning,
  shadowPromptRunning,
  snapshotSaving,
  exportingSnapshot,
  shadowPromptExporting,
  errorMessage,
  drillErrorMessage,
  snapshotMessage,
  shadowPromptMessage,
  diagnostics,
  readiness,
  trend,
  promptPreview,
  shadowPromptLatest,
  shadowPromptTrend,
  drillResult,
  drillStartChapter,
  drillEndChapter,
  drillEvidenceLimit,
  readinessLabel,
  blockerItems,
  warningItems,
  hasContent,
  hasLlmCalls,
  goNoGoItems,
  goNoGoReady,
  goNoGoTitle,
  latestSnapshot,
  shadowPromptChecklist,
  shadowPromptRatio,
  drillValidationMessage,
  canRunDrill,
  loadDiagnostics,
  saveGoNoGoSnapshot,
  runShadowPromptAudit,
  exportShadowPromptAudit,
  exportSnapshot,
  runDrill,
} = useNarrativeDiagnostics(toRef(props, "novelId"));
</script>

<style scoped>
.narrative-diagnostics {
  margin-bottom: 20px;
}

.diagnostics-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
  margin-bottom: 16px;
}

.diagnostics-header h3,
.diagnostics-header p {
  margin: 0;
}

.diagnostics-header p,
.diagnostics-empty {
  color: var(--ink-light);
  font-size: 13px;
}

.diagnostics-empty {
  padding: 24px;
  text-align: center;
}

.diagnostics-error {
  padding: 12px;
  color: var(--cinnabar-light);
  background: rgba(201, 64, 50, 0.1);
  border: 1px solid var(--cinnabar-light);
  border-radius: 4px;
  font-size: 13px;
}

@media (max-width: 760px) {
  .diagnostics-header {
    flex-direction: column;
  }
}
</style>
