<template>
  <div class="intervention-empty">
    {{ message }}
  </div>
</template>

<script setup>
defineProps({
  message: { type: String, required: true },
});
</script>

<style scoped>
.intervention-empty {
  padding: 22px;
  color: var(--ink-light);
  border: 1px dashed var(--border-ink);
  border-radius: 6px;
  text-align: center;
}
</style>
