<template>
  <div class="checkpoint-list">
    <GenerationCheckpointItem
      v-for="checkpoint in checkpoints"
      :key="checkpoint.task_id"
      :checkpoint="checkpoint"
      :format-checkpoint-time="formatCheckpointTime"
      @resume="$emit('resume', $event)"
    />
  </div>
</template>

<script setup>
import GenerationCheckpointItem from "./GenerationCheckpointItem.vue";

defineProps({
  checkpoints: { type: Array, default: () => [] },
  formatCheckpointTime: { type: Function, required: true },
});

defineEmits(["resume"]);
</script>

<style scoped>
.checkpoint-list {
  display: grid;
  gap: 10px;
}
</style>
