<template>
  <GeneratorConfig
    :scale-presets="scalePresets"
    :selected-scale="selectedScale"
    :config="config"
    :volume-list="volumeList"
    :volume-count="volumeCount"
    :estimated-words="estimatedWords"
    :current-scale-label="currentScaleLabel"
    :estimated-time="estimatedTime"
    :estimated-cost="estimatedCost"
    :provider-preflight="providerPreflight"
    :provider-preflight-running="providerPreflightRunning"
    :generation-readiness="generationReadiness"
    :generation-readiness-running="generationReadinessRunning"
    @select-scale="$emit('select-scale', $event)"
    @update:config="$emit('update:config', $event)"
    @update-volume="$emit('update-volume', $event)"
    @run-provider-preflight="$emit('run-provider-preflight')"
    @run-generation-readiness="$emit('run-generation-readiness')"
    @start-segment="$emit('start-segment', $event)"
  />

  <GenerationCheckpointPanel
    :checkpoints="checkpoints"
    :format-checkpoint-time="formatCheckpointTime"
    @refresh="$emit('refresh-checkpoints')"
    @resume="$emit('resume-checkpoint', $event)"
  />
</template>

<script setup>
import GeneratorConfig from "../GeneratorConfig.vue";
import GenerationCheckpointPanel from "./GenerationCheckpointPanel.vue";

defineProps({
  checkpoints: { type: Array, default: () => [] },
  config: { type: Object, required: true },
  currentScaleLabel: { type: String, default: "" },
  estimatedCost: { type: String, default: "" },
  estimatedTime: { type: String, default: "" },
  estimatedWords: { type: Number, default: 0 },
  formatCheckpointTime: { type: Function, required: true },
  providerPreflight: { type: Object, default: null },
  providerPreflightRunning: { type: Boolean, default: false },
  generationReadiness: { type: Object, default: null },
  generationReadinessRunning: { type: Boolean, default: false },
  scalePresets: { type: Array, default: () => [] },
  selectedScale: { type: String, default: "" },
  volumeCount: { type: Number, default: 0 },
  volumeList: { type: Array, default: () => [] },
});

defineEmits([
  "refresh-checkpoints",
  "resume-checkpoint",
  "select-scale",
  "update:config",
  "update-volume",
  "run-provider-preflight",
  "run-generation-readiness",
  "start-segment",
]);
</script>
