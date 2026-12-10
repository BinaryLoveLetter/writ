<template>
  <DashboardQuickGenerateModal
    v-if="showQuickGenerate"
    :quick-gen-step="quickGenStep"
    :recent-novels="recentNovels"
    :quick-novel="quickNovel"
    :preset-genres="presetGenres"
    @close="$emit('update:showQuickGenerate', false)"
    @update-step="$emit('update:quickGenStep', $event)"
    @start-generate="$emit('start-generate', $event)"
    @update-quick-novel-field="
      (field, value) => $emit('update-quick-novel-field', field, value)
    "
    @toggle-genre="$emit('toggle-genre', $event)"
    @create-and-generate="$emit('create-and-generate')"
  />

  <FullNovelGenerator
    v-if="generateNovelId"
    :novel-id="generateNovelId"
    :visible="!!generateNovelId"
    @close="$emit('update:generateNovelId', null)"
    @success="$emit('generate-success')"
  />

  <DashboardExamplePreviewModal
    v-if="showExamplePreview"
    :example-preview="examplePreview"
    @close="$emit('update:showExamplePreview', false)"
    @confirm-import="$emit('confirm-example-import')"
  />
</template>

<script setup>
import FullNovelGenerator from "../FullNovelGenerator.vue";
import DashboardExamplePreviewModal from "./DashboardExamplePreviewModal.vue";
import DashboardQuickGenerateModal from "./DashboardQuickGenerateModal.vue";

defineProps({
  examplePreview: {
    type: Object,
    default: null,
  },
  generateNovelId: {
    type: [Number, String],
    default: null,
  },
  presetGenres: {
    type: Array,
    default: () => [],
  },
  quickGenStep: {
    type: String,
    required: true,
  },
  quickNovel: {
    type: Object,
    required: true,
  },
  recentNovels: {
    type: Array,
    default: () => [],
  },
  showExamplePreview: {
    type: Boolean,
    default: false,
  },
  showQuickGenerate: {
    type: Boolean,
    default: false,
  },
});

defineEmits([
  "confirm-example-import",
  "create-and-generate",
  "generate-success",
  "start-generate",
  "toggle-genre",
  "update-quick-novel-field",
  "update:generateNovelId",
  "update:quickGenStep",
  "update:showExamplePreview",
  "update:showQuickGenerate",
]);
</script>
