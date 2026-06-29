<template>
  <div class="references-page">
    <ReferenceLibraryMain
      ref="libraryMainRef"
      v-bind="libraryProps"
      v-on="libraryEvents"
    />

    <ReferenceDialogStack
      ref="dialogStackRef"
      v-bind="dialogProps"
      v-on="dialogEvents"
    />
  </div>
</template>

<script setup>
import { ref } from "vue";
import ReferenceDialogStack from "./ReferenceDialogStack.vue";
import ReferenceLibraryMain from "./ReferenceLibraryMain.vue";

defineProps({
  dialogEvents: { type: Object, default: () => ({}) },
  dialogProps: { type: Object, required: true },
  libraryEvents: { type: Object, default: () => ({}) },
  libraryProps: { type: Object, required: true },
});

const libraryMainRef = ref(null);
const dialogStackRef = ref(null);

defineExpose({
  get fileInput() {
    return libraryMainRef.value?.fileInput;
  },
  scrollContentToTop() {
    dialogStackRef.value?.scrollContentToTop?.();
  },
});
</script>

<style scoped>
.references-page {
  animation: fadeIn 0.6s ease-in;
}
</style>
