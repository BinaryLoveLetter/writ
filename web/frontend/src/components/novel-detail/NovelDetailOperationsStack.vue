<template>
  <div>
    <CreationJourneyPanel :novel-id="novelId" @run-action="runJourneyAction" />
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
import { useRouter } from "vue-router";
import ChapterInterventionPanel from "../ChapterInterventionPanel.vue";
import CreationJourneyPanel from "../creation-journey/CreationJourneyPanel.vue";
import GenerationTaskCenter from "../GenerationTaskCenter.vue";
import LlmControlPanel from "../LlmControlPanel.vue";
import LongformRepairPlanPanel from "../LongformRepairPlanPanel.vue";
import NarrativeDiagnosticsPanel from "../NarrativeDiagnosticsPanel.vue";
import NextBestActionPanel from "../NextBestActionPanel.vue";
import PublishReadinessPanel from "../PublishReadinessPanel.vue";

const props = defineProps({
  novelId: {
    type: [Number, String],
    required: true,
  },
});

const router = useRouter();

function runJourneyAction(action) {
  if (action?.event === "open-characters") {
    router.push({
      path: "/characters",
      query: { novel_id: props.novelId },
    });
    return;
  }
  if (action?.event === "open-novel") {
    router.push({ path: `/novels/${props.novelId}` });
    return;
  }
  if (action?.event === "open-editor") {
    router.push({ path: "/editor", query: { novel_id: props.novelId } });
    return;
  }
  if (action?.event === "open-readiness") {
    scrollToSection("readiness");
    return;
  }
  if (action?.event === "open-export") {
    emit("open-export");
    return;
  }
  emit("open-generator");
}

const emit = defineEmits([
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
