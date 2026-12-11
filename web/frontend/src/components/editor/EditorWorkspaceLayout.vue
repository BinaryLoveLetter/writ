<template>
  <div class="editor-layout">
    <ChapterOutlinePanel
      :chapters="chapterList"
      :current-chapter-id="currentChapterId"
      :mobile-tab="mobileTab"
      :drag-index="dragIndex"
      :drag-over-index="dragOverIndex"
      @switch-chapter="$emit('switch-chapter', $event)"
      @create-chapter="$emit('create-chapter')"
      @drag-start="$emit('drag-start', $event)"
      @drag-over="$emit('drag-over', $event)"
      @drag-leave="$emit('drag-leave')"
      @drop="$emit('drop', $event)"
      @drag-end="$emit('drag-end')"
    />

    <ChapterEditorCanvas
      :current-chapter="currentChapter"
      :title="chapterTitle"
      :content="content"
      :mood-image-url="moodImageUrl"
      :paragraphs="paragraphs"
      @update:title="$emit('update:chapter-title', $event)"
      @update:content="$emit('update:content', $event)"
      @editor-keydown="$emit('editor-keydown', $event)"
      @close-mood-image="$emit('close-mood-image')"
    />

    <EvidenceChainPanel :chapter-id="currentChapter?.id" />

    <EditorAiPanel
      v-if="showAIPanel"
      :ai-tab="aiTab"
      :mobile-tab="mobileTab"
      :ai-loading="aiLoading"
      :is-speaking="isSpeaking"
      :director-input="directorInput"
      :director-type="directorType"
      :director-result="directorResult"
      :context-loading="contextLoading"
      :context-preview="contextPreview"
      :context-labels="contextLabels"
      :expanded-sections="expandedSections"
      :foreshadow-loading="foreshadowLoading"
      :foreshadows="foreshadows"
      :branch-loading="branchLoading"
      :branch-choices="branchChoices"
      :branch-status="branchStatus"
      :current-chapter="currentChapter"
      :tkg-loading="tkgLoading"
      :tkg-stats="tkgStats"
      :tkg-conflicts="tkgConflicts"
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
      :reader-loading="readerLoading"
      :reader-result="readerResult"
      :publish-loading="publishLoading"
      :publish-result="publishResult"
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
      :save-error="saveError"
      :save-message="saveMessage"
      :save-warning="saveWarning"
      :ai-loading-text="aiLoadingText"
      :stream-progress="streamProgress"
      @update:ai-tab="$emit('update:ai-tab', $event)"
      @generate-chapter="$emit('generate-chapter')"
      @continue-stream="$emit('continue-stream')"
      @suggest-continuation="$emit('suggest-continuation')"
      @check-consistency="$emit('check-consistency')"
      @summarize-text="$emit('summarize-text')"
      @expand-selection="$emit('expand-selection')"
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
      @load-context-preview="$emit('load-context-preview')"
      @load-quality-report="$emit('load-quality-report')"
      @load-foreshadows="$emit('load-foreshadows')"
      @load-branch-status="$emit('load-branch-status')"
      @load-tkg-data="$emit('load-tkg-data')"
      @load-reader-sim="$emit('load-reader-sim')"
      @toggle-context-section="$emit('toggle-context-section', $event)"
      @apply-choice="$emit('apply-choice', $event)"
      @generate-choices="$emit('generate-choices')"
      @extract-tkg="$emit('extract-tkg')"
      @refresh-tkg="$emit('refresh-tkg')"
      @ai-rewrite-chapter="$emit('ai-rewrite-chapter')"
      @load-cost-report="$emit('load-cost-report')"
      @export-epub="$emit('export-epub')"
      @export-pdf="$emit('export-pdf')"
      @generate-cover-prompt="$emit('generate-cover-prompt')"
      @generate-audiobook-script="$emit('generate-audiobook-script')"
      @update:outline-text="$emit('update:outline-text', $event)"
      @toggle-ref-selector="$emit('toggle-ref-selector')"
      @toggle-ref="$emit('toggle-ref', $event)"
      @update:reference-mode="$emit('update:reference-mode', $event)"
      @save-reference-settings="$emit('save-reference-settings')"
      @reload-references="$emit('reload-references')"
      @apply-ai-result="$emit('apply-ai-result')"
      @replace-ai-result="$emit('replace-ai-result')"
      @recheck-quality="$emit('recheck-quality')"
      @request-revision="$emit('request-revision', $event)"
    />
  </div>
</template>

<script setup>
import EvidenceChainPanel from "./EvidenceChainPanel.vue";
import ChapterEditorCanvas from "./ChapterEditorCanvas.vue";
import ChapterOutlinePanel from "./ChapterOutlinePanel.vue";
import EditorAiPanel from "./EditorAiPanel.vue";

defineProps({
  aiDetectResult: { type: Object, default: null },
  aiLoading: { type: Boolean, default: false },
  aiLoadingText: { type: String, default: "" },
  aiResult: { type: String, default: "" },
  aiResultSource: { type: String, default: "" },
  aiResultStale: { type: Boolean, default: false },
  aiApplying: { type: Boolean, default: false },
  saveError: { type: String, default: "" },
  saveMessage: { type: String, default: "" },
  saveWarning: { type: String, default: "" },
  aiRewriteResult: { type: Object, default: null },
  aiRewriting: { type: Boolean, default: false },
  aiTab: { type: String, default: "actions" },
  antiSlopResult: { type: Object, default: null },
  availableRefs: { type: Array, default: () => [] },
  branchChoices: { type: Array, default: () => [] },
  branchLoading: { type: Boolean, default: false },
  branchStatus: { type: Object, default: null },
  chapterList: { type: Array, default: () => [] },
  chapterTitle: { type: String, default: "" },
  checklistReport: { type: Object, default: null },
  content: { type: String, default: "" },
  contextLabels: { type: Object, default: () => ({}) },
  contextLoading: { type: Boolean, default: false },
  contextPreview: { type: Object, default: null },
  costReport: { type: Object, default: null },
  currentChapter: { type: Object, default: null },
  currentChapterId: { type: String, default: "" },
  directorInput: { type: String, default: "" },
  directorResult: { type: Object, default: null },
  directorType: { type: String, default: "" },
  dragIndex: { type: Number, default: null },
  dragOverIndex: { type: Number, default: null },
  expandedSections: { type: Object, default: () => ({}) },
  foreshadowLoading: { type: Boolean, default: false },
  foreshadows: { type: Array, default: () => [] },
  isSpeaking: { type: Boolean, default: false },
  mobileTab: { type: String, default: "editor" },
  moodImageUrl: { type: String, default: "" },
  outlineText: { type: String, default: "" },
  paragraphs: { type: Number, default: 0 },
  publishLoading: { type: Boolean, default: false },
  publishResult: { type: Object, default: null },
  qualityLoading: { type: Boolean, default: false },
  qualityReport: { type: Object, default: null },
  readerLoading: { type: Boolean, default: false },
  readerResult: { type: Object, default: null },
  refLoading: { type: Boolean, default: false },
  refLoadError: { type: String, default: "" },
  referenceMode: { type: String, default: "auto" },
  referenceDirty: { type: Boolean, default: false },
  referenceSaving: { type: Boolean, default: false },
  referenceSaveError: { type: String, default: "" },
  ruleAuditResult: { type: Object, default: null },
  selectedRefIds: { type: Array, default: () => [] },
  showAIPanel: { type: Boolean, default: false },
  showOutlineInput: { type: Boolean, default: false },
  showRefSelector: { type: Boolean, default: false },
  streamProgress: { type: Number, default: 0 },
  tkgConflicts: { type: Array, default: () => [] },
  tkgLoading: { type: Boolean, default: false },
  tkgStats: { type: Object, default: null },
  writingChecklist: { type: Array, default: () => [] },
});

defineEmits([
  "ai-detect-chapter",
  "ai-rewrite-chapter",
  "anti-slop-check",
  "apply-ai-result",
  "apply-choice",
  "check-checklist",
  "check-consistency",
  "close-mood-image",
  "continue-stream",
  "create-chapter",
  "director-expand",
  "drag-end",
  "drag-leave",
  "drag-over",
  "drag-start",
  "drop",
  "editor-keydown",
  "expand-selection",
  "export-epub",
  "export-pdf",
  "extract-tkg",
  "generate-audiobook-script",
  "generate-chapter",
  "generate-checklist",
  "generate-choices",
  "generate-cover-prompt",
  "generate-mood-image",
  "insert-director-result",
  "load-branch-status",
  "load-context-preview",
  "load-cost-report",
  "load-foreshadows",
  "load-quality-report",
  "load-reader-sim",
  "load-tkg-data",
  "refresh-tkg",
  "replace-ai-result",
  "rule-audit-check",
  "self-check-chapter",
  "summarize-text",
  "suggest-continuation",
  "switch-chapter",
  "toggle-context-section",
  "toggle-ref",
  "update:reference-mode",
  "save-reference-settings",
  "reload-references",
  "toggle-ref-selector",
  "toggle-speech",
  "update:ai-tab",
  "update:chapter-title",
  "update:content",
  "update:director-input",
  "update:director-type",
  "update:outline-text",
  "recheck-quality",
  "request-revision",
]);
</script>

<style scoped>
.editor-layout {
  display: grid;
  grid-template-columns: 220px 1fr 320px;
  gap: 16px;
  min-height: 700px;
}

@media (max-width: 1200px) {
  .editor-layout {
    grid-template-columns: 1fr;
  }

  .outline-panel,
  .ai-panel {
    display: none;
  }

  .outline-panel.mobile-show,
  .ai-panel.mobile-show {
    display: block;
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    bottom: 60px;
    z-index: 200;
    max-height: none;
    border-radius: 0;
    overflow-y: auto;
  }
}
</style>
