<template>
  <div>
    <div id="section-tasks"></div>
    <GenerationTaskCenter
      :novel-id="novelId"
      @open-chapter-number="$emit('open-chapter-number', $event)"
      @task-changed="$emit('task-changed')"
    />

    <NextBestActionPanel
      :novel-id="novelId"
      @open-chapter="$emit('open-chapter-number', $event)"
      @open-readiness="scrollToSection('readiness')"
      @open-generator="$emit('open-generator')"
      @open-export="$emit('open-export')"
    />

    <div id="section-readiness"></div>
    <PublishReadinessPanel
      :novel-id="novelId"
      @open-chapter-number="$emit('open-chapter-number', $event)"
    />

    <LongformRepairPlanPanel
      :novel-id="novelId"
      @open-chapter-number="$emit('open-chapter-number', $event)"
    />

    <div id="section-narrative"></div>
    <NarrativeDiagnosticsPanel :novel-id="novelId" />

    <ChapterInterventionPanel
      :novel-id="novelId"
      @open-chapter="$emit('open-chapter-number', $event)"
      @run-checklist="$emit('open-chapter-number', $event)"
      @run-quality-check="$emit('open-chapter-number', $event)"
    />

    <LlmControlPanel :novel-id="novelId" />
  </div>
</template>

<script setup>
import ChapterInterventionPanel from "../ChapterInterventionPanel.vue";
import GenerationTaskCenter from "../GenerationTaskCenter.vue";
import LlmControlPanel from "../LlmControlPanel.vue";
import LongformRepairPlanPanel from "../LongformRepairPlanPanel.vue";
import NarrativeDiagnosticsPanel from "../NarrativeDiagnosticsPanel.vue";
import NextBestActionPanel from "../NextBestActionPanel.vue";
import PublishReadinessPanel from "../PublishReadinessPanel.vue";

defineProps({
  novelId: {
    type: [Number, String],
    required: true,
  },
});

defineEmits([
  "open-chapter-number",
  "task-changed",
  "open-generator",
  "open-export",
]);

function scrollToSection(section) {
  const el = document.getElementById(`section-${section}`);
  if (el) {
    el.scrollIntoView({ behavior: "smooth", block: "start" });
  }
}
</script>
