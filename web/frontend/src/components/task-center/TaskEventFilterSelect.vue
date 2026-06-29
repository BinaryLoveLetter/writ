<template>
  <select
    :value="modelValue"
    :aria-label="ariaLabel"
    :data-testid="testId"
    @change="$emit('change', $event.target.value)"
  >
    <option v-for="option in options" :key="option.value" :value="option.value">
      {{ option.label }}
    </option>
  </select>
</template>

<script setup>
defineProps({
  ariaLabel: {
    type: String,
    required: true,
  },
  modelValue: {
    type: String,
    default: "",
  },
  options: {
    type: Array,
    default: () => [],
  },
  testId: {
    type: String,
    required: true,
  },
});

defineEmits(["change"]);
</script>

<style scoped>
select {
  min-height: 32px;
  max-width: 180px;
  padding: 6px 28px 6px 9px;
  color: var(--paper-white);
  border: 1px solid rgba(144, 202, 249, 0.24);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.22);
  font-size: 12px;
}
</style>
