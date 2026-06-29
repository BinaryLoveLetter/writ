<template>
  <div class="config-section">
    <ConfigScaleSelector
      :scale-presets="scalePresets"
      :selected-scale="selectedScale"
      @select-scale="$emit('select-scale', $event)"
    />

    <ChapterStructureConfig
      :selected-scale="selectedScale"
      :config="config"
      :volume-list="volumeList"
      :volume-count="volumeCount"
      :estimated-words="estimatedWords"
      @update:config="$emit('update:config', $event)"
      @update-volume="$emit('update-volume', $event)"
    />

    <GenerationBehaviorConfig
      :config="config"
      @update:config="$emit('update:config', $event)"
    />

    <GenerationReadinessPanel
      :readiness="generationReadiness"
      :readiness-running="generationReadinessRunning"
      :provider-preflight="providerPreflight"
      :provider-preflight-running="providerPreflightRunning"
      @run="$emit('run-generation-readiness')"
      @start-segment="$emit('start-segment', $event)"
    />

    <GenerationEstimateSummary
      :config="config"
      :volume-count="volumeCount"
      :estimated-words="estimatedWords"
      :current-scale-label="currentScaleLabel"
      :estimated-time="estimatedTime"
      :estimated-cost="estimatedCost"
    />
  </div>
</template>

<script setup>
import ChapterStructureConfig from "./generator-config/ChapterStructureConfig.vue";
import ConfigScaleSelector from "./generator-config/ConfigScaleSelector.vue";
import GenerationBehaviorConfig from "./generator-config/GenerationBehaviorConfig.vue";
import GenerationEstimateSummary from "./generator-config/GenerationEstimateSummary.vue";
import GenerationReadinessPanel from "./generator-config/GenerationReadinessPanel.vue";

defineProps({
  scalePresets: { type: Array, required: true },
  selectedScale: { type: String, required: true },
  config: { type: Object, required: true },
  volumeList: { type: Array, required: true },
  volumeCount: { type: Number, default: 0 },
  estimatedWords: { type: String, default: "0" },
  currentScaleLabel: { type: String, default: "" },
  estimatedTime: { type: String, default: "" },
  estimatedCost: { type: String, default: "0" },
  providerPreflight: { type: Object, default: null },
  providerPreflightRunning: { type: Boolean, default: false },
  generationReadiness: { type: Object, default: null },
  generationReadinessRunning: { type: Boolean, default: false },
});

defineEmits([
  "select-scale",
  "update:config",
  "update-volume",
  "run-provider-preflight",
  "run-generation-readiness",
  "start-segment",
]);
</script>
