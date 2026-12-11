<template>
  <aside
    class="ai-panel gothic-card"
    :class="{ 'mobile-show': mobileTab === 'ai' }"
  >
    <h3>🤖 AI助手</h3>

    <EditorAiTabs :active-tab="aiTab" :tabs="tabs" @select-tab="selectTab" />

    <EditorAiActionsTab
      v-if="aiTab === 'actions'"
      :ai-loading="aiLoading"
      :is-speaking="isSpeaking"
      :director-input="directorInput"
      :director-type="directorType"
      :director-result="directorResult"
      @generate-chapter="$emit('generate-chapter')"
      @continue-stream="$emit('continue-stream')"
      @suggest-continuation="$emit('suggest-continuation')"
      @check-consistency="$emit('check-consistency')"
      @summarize-text="$emit('summarize-text')"
      @expand-selection="$emit('expand-selection', $event)"
      @self-check-chapter="$emit('self-check-chapter')"
      @anti-slop-check="$emit('anti-slop-check')"
      @ai-detect-chapter="$emit('ai-detect-chapter')"
      @rule-audit-check="$emit('rule-audit-check')"
      @toggle-speech="$emit('toggle-speech')"
      @generate-mood-image="$emit('generate-mood-image')"
      @generate-checklist="$emit('generate-checklist')"
      @check-checklist="$emit('check-checklist')"
      @update:director-input="$emit('update:director-input', $event)"
      @update:director-type="$emit('update:director-type', $event)"
      @director-expand="$emit('director-expand')"
      @insert-director-result="$emit('insert-director-result')"
    />

    <EditorContextPanel
      v-if="aiTab === 'context'"
      :loading="contextLoading"
      :context-preview="contextPreview"
      :context-labels="contextLabels"
      :expanded-sections="expandedSections"
      @toggle-section="$emit('toggle-context-section', $event)"
    />

    <EditorForeshadowPanel
      v-if="aiTab === 'foreshadow'"
      :loading="foreshadowLoading"
      :foreshadows="foreshadows"
    />

    <EditorBranchPanel
      v-if="aiTab === 'branch'"
      :loading="branchLoading"
      :branch-choices="branchChoices"
      :branch-status="branchStatus"
      :current-chapter="currentChapter"
      @apply-choice="$emit('apply-choice', $event)"
      @generate-choices="$emit('generate-choices')"
    />

    <EditorTkgPanel
      v-if="aiTab === 'tkg'"
      :loading="tkgLoading"
      :tkg-stats="tkgStats"
      :tkg-conflicts="tkgConflicts"
      @extract-tkg="$emit('extract-tkg')"
      @refresh-tkg="$emit('refresh-tkg')"
    />

    <EditorQualityPanel
      v-if="aiTab === 'quality'"
      :quality-loading="qualityLoading"
      :quality-report="qualityReport"
      :anti-slop-result="antiSlopResult"
      :rule-audit-result="ruleAuditResult"
      :ai-detect-result="aiDetectResult"
      :ai-rewriting="aiRewriting"
      :ai-rewrite-result="aiRewriteResult"
      :cost-report="costReport"
      :writing-checklist="writingChecklist"
      :checklist-report="checklistReport"
      @ai-rewrite-chapter="$emit('ai-rewrite-chapter')"
      @load-cost-report="$emit('load-cost-report')"
      @generate-checklist="$emit('generate-checklist')"
      @check-checklist="$emit('check-checklist')"
      @recheck-quality="$emit('recheck-quality')"
      @request-revision="$emit('request-revision', $event)"
    />

    <EditorReaderPanel
      v-if="aiTab === 'reader'"
      :loading="readerLoading"
      :reader-result="readerResult"
      @load-reader-sim="$emit('load-reader-sim')"
    />

    <EditorPublishPanel
      v-if="aiTab === 'publish'"
      :loading="publishLoading"
      :publish-result="publishResult"
      @export-epub="$emit('export-epub')"
      @export-pdf="$emit('export-pdf')"
      @generate-cover-prompt="$emit('generate-cover-prompt')"
      @generate-audiobook-script="$emit('generate-audiobook-script')"
    />

    <EditorAiResultPanel
      :show-outline-input="showOutlineInput"
      :outline-text="outlineText"
      :show-ref-selector="showRefSelector"
      :available-refs="availableRefs"
      :selected-ref-ids="selectedRefIds"
      :ref-loading="refLoading"
      :ref-load-error="refLoadError"
      :reference-mode="referenceMode"
      :reference-dirty="referenceDirty"
      :reference-saving="referenceSaving"
      :reference-save-error="referenceSaveError"
      :ai-result="aiResult"
      :ai-result-source="aiResultSource"
      :ai-result-stale="aiResultStale"
      :ai-applying="aiApplying"
      :ai-loading="aiLoading"
      :save-error="saveError"
      :save-message="saveMessage"
      :save-warning="saveWarning"
      @update:outline-text="$emit('update:outline-text', $event)"
      @toggle-ref-selector="$emit('toggle-ref-selector')"
      @toggle-ref="$emit('toggle-ref', $event)"
      @update:reference-mode="$emit('update:reference-mode', $event)"
      @save-reference-settings="$emit('save-reference-settings')"
      @reload-references="$emit('reload-references')"
      @apply-ai-result="$emit('apply-ai-result')"
      @replace-ai-result="$emit('replace-ai-result')"
    />

    <EditorAiLoadingPanel
      :ai-loading="aiLoading"
      :loading-text="aiLoadingText"
      :stream-progress="streamProgress"
    />
  </aside>
</template>

<script setup>
import EditorAiActionsTab from "./EditorAiActionsTab.vue";
import EditorAiLoadingPanel from "./EditorAiLoadingPanel.vue";
import EditorAiResultPanel from "./EditorAiResultPanel.vue";
import EditorAiTabs from "./EditorAiTabs.vue";
import EditorBranchPanel from "./EditorBranchPanel.vue";
import EditorContextPanel from "./EditorContextPanel.vue";
import EditorForeshadowPanel from "./EditorForeshadowPanel.vue";
import EditorPublishPanel from "./EditorPublishPanel.vue";
import EditorQualityPanel from "./EditorQualityPanel.vue";
import EditorReaderPanel from "./EditorReaderPanel.vue";
import EditorTkgPanel from "./EditorTkgPanel.vue";

defineProps({
  aiTab: { type: String, required: true },
  mobileTab: { type: String, required: true },
  aiLoading: { type: Boolean, default: false },
  isSpeaking: { type: Boolean, default: false },
  directorInput: { type: String, default: "" },
  directorType: { type: String, default: "" },
  directorResult: { type: Object, default: null },
  contextLoading: { type: Boolean, default: false },
  contextPreview: { type: Object, default: null },
  contextLabels: { type: Object, required: true },
  expandedSections: { type: Object, required: true },
  foreshadowLoading: { type: Boolean, default: false },
  foreshadows: { type: Array, default: () => [] },
  branchLoading: { type: Boolean, default: false },
  branchChoices: { type: Array, default: () => [] },
  branchStatus: { type: Object, default: null },
  currentChapter: { type: Object, default: null },
  tkgLoading: { type: Boolean, default: false },
  tkgStats: { type: Object, default: null },
  tkgConflicts: { type: Array, default: () => [] },
  qualityLoading: { type: Boolean, default: false },
  qualityReport: { type: Object, default: null },
  antiSlopResult: { type: Object, default: null },
  ruleAuditResult: { type: Object, default: null },
  aiDetectResult: { type: Object, default: null },
  aiRewriting: { type: Boolean, default: false },
  aiRewriteResult: { type: Object, default: null },
  costReport: { type: Object, default: null },
  writingChecklist: { type: Array, default: () => [] },
  checklistReport: { type: Object, default: null },
  readerLoading: { type: Boolean, default: false },
  readerResult: { type: Object, default: null },
  publishLoading: { type: Boolean, default: false },
  publishResult: { type: Object, default: null },
  showOutlineInput: { type: Boolean, default: false },
  outlineText: { type: String, default: "" },
  showRefSelector: { type: Boolean, default: false },
  availableRefs: { type: Array, default: () => [] },
  selectedRefIds: { type: Array, default: () => [] },
  refLoading: { type: Boolean, default: false },
  refLoadError: { type: String, default: "" },
  referenceMode: { type: String, default: "auto" },
  referenceDirty: { type: Boolean, default: false },
  referenceSaving: { type: Boolean, default: false },
  referenceSaveError: { type: String, default: "" },
  aiResult: { type: String, default: "" },
  aiResultSource: { type: String, default: "" },
  aiResultStale: { type: Boolean, default: false },
  aiApplying: { type: Boolean, default: false },
  saveError: { type: String, default: "" },
  saveMessage: { type: String, default: "" },
  saveWarning: { type: String, default: "" },
  aiLoadingText: { type: String, default: "" },
  streamProgress: { type: Number, default: 0 },
});

const emit = defineEmits([
  "update:ai-tab",
  "generate-chapter",
  "continue-stream",
  "suggest-continuation",
  "check-consistency",
  "summarize-text",
  "expand-selection",
  "self-check-chapter",
  "anti-slop-check",
  "ai-detect-chapter",
  "rule-audit-check",
  "toggle-speech",
  "generate-mood-image",
  "generate-checklist",
  "check-checklist",
  "update:director-input",
  "update:director-type",
  "director-expand",
  "insert-director-result",
  "load-context-preview",
  "load-quality-report",
  "load-foreshadows",
  "load-branch-status",
  "load-tkg-data",
  "load-reader-sim",
  "toggle-context-section",
  "apply-choice",
  "generate-choices",
  "extract-tkg",
  "refresh-tkg",
  "ai-rewrite-chapter",
  "load-cost-report",
  "export-epub",
  "export-pdf",
  "generate-cover-prompt",
  "generate-audiobook-script",
  "update:outline-text",
  "toggle-ref-selector",
  "toggle-ref",
  "update:reference-mode",
  "save-reference-settings",
  "reload-references",
  "apply-ai-result",
  "replace-ai-result",
  "recheck-quality",
  "request-revision",
]);

const tabs = [
  { key: "actions", label: "操作" },
  { key: "context", label: "上下文", loadEvent: "load-context-preview" },
  { key: "quality", label: "质量", loadEvent: "load-quality-report" },
  { key: "foreshadow", label: "伏笔", loadEvent: "load-foreshadows" },
  { key: "branch", label: "分支", loadEvent: "load-branch-status" },
  { key: "tkg", label: "图谱", loadEvent: "load-tkg-data" },
  { key: "reader", label: "读者", loadEvent: "load-reader-sim" },
  { key: "publish", label: "出版" },
];

function selectTab(tabKey) {
  emit("update:ai-tab", tabKey);
  const tab = tabs.find((item) => item.key === tabKey);
  if (tab?.loadEvent) {
    emit(tab.loadEvent);
  }
}
</script>

<style scoped>
.ai-panel {
  height: fit-content;
  display: flex;
  flex-direction: column;
  gap: 15px;
  padding: 16px;
}

.ai-panel h3 {
  color: var(--cinnabar);
  margin-bottom: 10px;
  font-size: 15px;
  letter-spacing: 1px;
}

@media (max-width: 1200px) {
  .ai-panel.mobile-show {
    display: block;
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    bottom: 60px;
    height: auto;
    z-index: 200;
    max-height: none;
    border-radius: 0;
    overflow-y: auto;
  }
}
</style>
