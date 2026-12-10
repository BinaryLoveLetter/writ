<template>
  <div class="task-empty">
    {{ message }}
  </div>
</template>

<script setup>
defineProps({
  message: {
    type: String,
    required: true,
  },
});
</script>

<style scoped>
.task-empty {
  padding: 24px;
  color: var(--ink-light);
  text-align: center;
  border: 1px dashed var(--border-ink);
  border-radius: 6px;
}
</style>
