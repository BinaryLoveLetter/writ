<template>
  <ReferenceSettingsField
    :id-prefix="idPrefix"
    :reference-mode="settings.reference_mode"
    :selected-ref-ids="settings.reference_ids"
    :available-refs="availableRefs"
    :loading="refLoading"
    :load-error="refLoadError"
    @update:reference-mode="
      $emit('update-field', { field: 'reference_mode', value: $event })
    "
    @toggle-ref="toggleReference"
    @reload="loadAvailableRefs"
  />
</template>

<script setup>
import { computed, watch } from "vue";
import ReferenceSettingsField from "../ReferenceSettingsField.vue";
import { useReferenceCandidates } from "../../composables/useReferenceCandidates";
import {
  nextSelectedReferenceIds,
  referenceSettingsForNovel,
} from "../../utils/editorReferences";

const props = defineProps({
  novel: { type: Object, required: true },
  idPrefix: { type: String, required: true },
});
const emit = defineEmits(["update-field"]);
const settings = computed(() => referenceSettingsForNovel(props.novel));
const genre = computed(
  () => props.novel.genres?.join(",") || props.novel.genre || "",
);
const { availableRefs, refLoading, refLoadError, loadAvailableRefs } =
  useReferenceCandidates({
    getGenre: () => genre.value,
    enabled: () => settings.value.reference_mode === "manual",
  });

watch(
  [() => props.novel.id, genre, () => settings.value.reference_mode],
  loadAvailableRefs,
  { immediate: true },
);

function toggleReference(refId) {
  const next = nextSelectedReferenceIds({
    selectedIds: settings.value.reference_ids,
    refId: String(refId).trim(),
  });
  if (!next.exceeded)
    emit("update-field", { field: "reference_ids", value: next.selectedIds });
}
</script>
