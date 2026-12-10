<template>
  <div class="checkpoint-block">
    <h4>可恢复断点</h4>
    <div class="checkpoint-list">
      <CheckpointRow
        v-for="checkpoint in checkpoints"
        :key="checkpoint.task_id"
        :checkpoint="checkpoint"
        :action-loading="actionTaskId === checkpoint.task_id"
        @resume="$emit('resume', $event)"
      />
    </div>
  </div>
</template>

<script setup>
import CheckpointRow from "./CheckpointRow.vue";

defineProps({
  actionTaskId: {
    type: String,
    default: "",
  },
  checkpoints: {
    type: Array,
    default: () => [],
  },
});

defineEmits(["resume"]);
</script>

<style scoped>
.checkpoint-list {
  display: grid;
  gap: 12px;
}

.checkpoint-block {
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid var(--border-ink);
}

.checkpoint-block h4 {
  margin: 0 0 12px 0;
  color: var(--gold-accent);
  font-size: 15px;
}
</style>
