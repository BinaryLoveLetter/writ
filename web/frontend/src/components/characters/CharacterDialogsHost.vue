<template>
  <CharacterFormDialog
    :model-value="showDialog"
    :form-data="formData"
    :is-editing="isEditing"
    @close="$emit('update:showDialog', false)"
    @save="$emit('save-form')"
    @update-field="$emit('update-field', $event)"
    @update:model-value="$emit('update:showDialog', $event)"
  />

  <CharacterTemplateDialog
    :model-value="showTemplateDialog"
    :template-char="templateChar"
    :templates="characterTemplates"
    @close="$emit('update:showTemplateDialog', false)"
    @create="$emit('create-template')"
    @update-template-field="$emit('update-template-field', $event)"
  />

  <CharacterRelationshipGraphDialog
    :model-value="showRelationshipGraph"
    :nodes="relNodes"
    :links="relLinks"
    @close="$emit('update:showRelationshipGraph', false)"
  />
</template>

<script setup>
import CharacterFormDialog from "./CharacterFormDialog.vue";
import CharacterRelationshipGraphDialog from "./CharacterRelationshipGraphDialog.vue";
import CharacterTemplateDialog from "./CharacterTemplateDialog.vue";

defineProps({
  characterTemplates: {
    type: Array,
    default: () => [],
  },
  formData: {
    type: Object,
    required: true,
  },
  isEditing: {
    type: Boolean,
    default: false,
  },
  relLinks: {
    type: Array,
    default: () => [],
  },
  relNodes: {
    type: Array,
    default: () => [],
  },
  showDialog: {
    type: Boolean,
    default: false,
  },
  showRelationshipGraph: {
    type: Boolean,
    default: false,
  },
  showTemplateDialog: {
    type: Boolean,
    default: false,
  },
  templateChar: {
    type: Object,
    required: true,
  },
});

defineEmits([
  "create-template",
  "save-form",
  "update-field",
  "update-template-field",
  "update:showDialog",
  "update:showRelationshipGraph",
  "update:showTemplateDialog",
]);
</script>
