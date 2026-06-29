<template>
  <div v-if="checkpoints.length > 0" class="checkpoint-panel">
    <GenerationCheckpointHeader @refresh="$emit('refresh')" />
    <GenerationCheckpointList
      :checkpoints="checkpoints"
      :format-checkpoint-time="formatCheckpointTime"
      @resume="$emit('resume', $event)"
    />
  </div>
</template>

<script setup>
import GenerationCheckpointHeader from "./GenerationCheckpointHeader.vue";
import GenerationCheckpointList from "./GenerationCheckpointList.vue";

defineProps({
  checkpoints: { type: Array, default: () => [] },
  formatCheckpointTime: { type: Function, required: true },
});

defineEmits(["refresh", "resume"]);
</script>

<style scoped>
.checkpoint-panel {
  margin-top: 20px;
  padding: 16px;
  border: 1px solid var(--border-gold);
  border-radius: 6px;
  background: rgba(15, 15, 18, 0.55);
}
</style>
