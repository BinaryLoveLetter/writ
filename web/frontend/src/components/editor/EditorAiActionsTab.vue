<template>
  <div>
    <EditorAiActionButtons
      :ai-loading="aiLoading"
      :is-speaking="isSpeaking"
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
    />
    <EditorDirectorMode
      :input="directorInput"
      :type="directorType"
      :result="directorResult"
      :ai-loading="aiLoading"
      @update:input="$emit('update:director-input', $event)"
      @update:type="$emit('update:director-type', $event)"
      @expand="$emit('director-expand')"
      @insert-result="$emit('insert-director-result')"
    />
  </div>
</template>

<script setup>
import EditorAiActionButtons from "./EditorAiActionButtons.vue";
import EditorDirectorMode from "./EditorDirectorMode.vue";

defineProps({
  aiLoading: {
    type: Boolean,
    default: false,
  },
  isSpeaking: {
    type: Boolean,
    default: false,
  },
  directorInput: {
    type: String,
    default: "",
  },
  directorType: {
    type: String,
    default: "",
  },
  directorResult: {
    type: Object,
    default: null,
  },
});

defineEmits([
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
]);
</script>
