<template>
  <NovelCreateDialog
    :model-value="showCreateDialog"
    :create-form="createForm"
    :save-error="dialogSaveError"
    :custom-genre="customGenre"
    :preset-genres="presetGenres"
    :quick-setup-data="quickSetupData"
    :selected-variant="selectedVariant"
    :variant-loading="variantLoading"
    :variants="variants"
    @add-custom-genre="$emit('add-custom-genre')"
    @close="$emit('close')"
    @create="$emit('create')"
    @generate-variants="$emit('generate-variants')"
    @quick-setup="$emit('quick-setup')"
    @remove-genre="$emit('remove-genre', $event)"
    @select-variant="$emit('select-variant', $event)"
    @toggle-genre="$emit('toggle-genre', $event)"
    @update-create-field="$emit('update-create-field', $event)"
    @update-custom-genre="$emit('update-custom-genre', $event)"
    @update:model-value="$emit('update:showCreateDialog', $event)"
  />

  <NovelEditDialog
    :model-value="showEditDialog"
    :custom-genre="customEditGenre"
    :novel="currentNovel"
    :save-error="dialogSaveError"
    :preset-genres="presetGenres"
    @add-custom-genre="$emit('add-custom-edit-genre')"
    @close="$emit('close')"
    @remove-genre="$emit('remove-edit-genre', $event)"
    @save="$emit('save')"
    @toggle-genre="$emit('toggle-edit-genre', $event)"
    @update-custom-genre="$emit('update-custom-edit-genre', $event)"
    @update-novel-field="$emit('update-novel-field', $event)"
    @update:model-value="$emit('update:showEditDialog', $event)"
  />

  <NovelDeleteDialog
    :model-value="showDeleteDialog"
    :novel="deleteTarget"
    @cancel="$emit('cancel-delete')"
    @confirm="$emit('confirm-delete')"
    @update:model-value="$emit('update:showDeleteDialog', $event)"
  />
</template>

<script setup>
import NovelCreateDialog from "./NovelCreateDialog.vue";
import NovelDeleteDialog from "./NovelDeleteDialog.vue";
import NovelEditDialog from "./NovelEditDialog.vue";

defineProps({
  dialogSaveError: { type: String, default: "" },
  createForm: {
    type: Object,
    required: true,
  },
  currentNovel: {
    type: Object,
    default: null,
  },
  customEditGenre: {
    type: String,
    default: "",
  },
  customGenre: {
    type: String,
    default: "",
  },
  deleteTarget: {
    type: Object,
    default: null,
  },
  presetGenres: {
    type: Array,
    required: true,
  },
  quickSetupData: {
    type: Object,
    default: null,
  },
  selectedVariant: {
    type: Object,
    default: null,
  },
  showCreateDialog: {
    type: Boolean,
    default: false,
  },
  showDeleteDialog: {
    type: Boolean,
    default: false,
  },
  showEditDialog: {
    type: Boolean,
    default: false,
  },
  variantLoading: {
    type: Boolean,
    default: false,
  },
  variants: {
    type: Array,
    default: () => [],
  },
});

defineEmits([
  "add-custom-edit-genre",
  "add-custom-genre",
  "cancel-delete",
  "close",
  "confirm-delete",
  "create",
  "generate-variants",
  "quick-setup",
  "remove-edit-genre",
  "remove-genre",
  "save",
  "select-variant",
  "toggle-edit-genre",
  "toggle-genre",
  "update-create-field",
  "update-custom-edit-genre",
  "update-custom-genre",
  "update-novel-field",
  "update:showCreateDialog",
  "update:showDeleteDialog",
  "update:showEditDialog",
]);
</script>
