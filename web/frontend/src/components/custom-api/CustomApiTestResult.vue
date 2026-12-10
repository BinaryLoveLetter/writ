<template>
  <div
    v-if="testResult.message"
    class="test-result"
    :class="{ success: testResult.success, error: !testResult.success }"
  >
    <p>{{ testResult.message }}</p>
  </div>
</template>

<script setup>
defineProps({
  testResult: {
    type: Object,
    required: true,
  },
});
</script>

<style scoped>
.test-result {
  margin-top: 20px;
  padding: 15px;
  border-radius: 6px;
  border-left: 4px solid;
}

.test-result.success {
  background: rgba(45, 80, 22, 0.2);
  border-color: var(--jade-green);
  color: var(--jade-light);
}

.test-result.error {
  background: rgba(194, 58, 43, 0.15);
  border-color: var(--cinnabar);
  color: var(--cinnabar);
}
</style>
