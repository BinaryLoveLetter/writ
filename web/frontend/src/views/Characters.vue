<template>
  <div class="characters-page" data-testid="characters-page">
    <CharacterPageHeader
      v-model:selected-novel-id="selectedNovelId"
      :has-route-novel="!!route.query.novel_id"
      :novel-id="novelId"
      :novels="novelStore.novels"
      @back="$router.back()"
      @batch="batchCreateCharacters"
      @create="openCreateDialog"
      @relationship="showRelationshipGraph = true"
      @template="openTemplateDialog"
    />

    <CharacterBrowseState
      :characters="characterStore.characters"
      :loading="characterStore.loading"
      :novel-id="novelId"
      @create="openCreateDialog"
      @delete="deleteCharacter"
      @edit="openEditDialog"
    />

    <CharacterStatusCards :novel-id="novelId" />
    <CharacterIssuesPanel :novel-id="novelId" />

    <CharacterDialogsHost
      v-model:show-dialog="showDialog"
      v-model:show-relationship-graph="showRelationshipGraph"
      v-model:show-template-dialog="showTemplateDialog"
      :character-templates="characterTemplates"
      :form-data="formData"
      :is-editing="isEditing"
      :links="relLinks"
      :nodes="relNodes"
      :template-char="templateChar"
      @create-template="createFromTemplate"
      @save-form="isEditing ? updateCharacter() : createCharacter()"
      @update-field="updateFormField"
      @update-template-field="updateTemplateField"
    />
  </div>
</template>

<script setup>
import { useRoute } from "vue-router";
import CharacterIssuesPanel from "../components/CharacterIssuesPanel.vue";
import CharacterStatusCards from "../components/CharacterStatusCards.vue";
import CharacterBrowseState from "../components/characters/CharacterBrowseState.vue";
import CharacterDialogsHost from "../components/characters/CharacterDialogsHost.vue";
import CharacterPageHeader from "../components/characters/CharacterPageHeader.vue";
import { useCharactersPage } from "../composables/useCharactersPage";

const route = useRoute();
const {
  characterStore,
  novelStore,
  selectedNovelId,
  showDialog,
  showTemplateDialog,
  showRelationshipGraph,
  characterTemplates,
  templateChar,
  relNodes,
  relLinks,
  isEditing,
  formData,
  novelId,
  batchCreateCharacters,
  createCharacter,
  createFromTemplate,
  deleteCharacter,
  openCreateDialog,
  openEditDialog,
  openTemplateDialog,
  updateCharacter,
  updateFormField,
  updateTemplateField,
} = useCharactersPage(route);
</script>

<style scoped>
.characters-page {
  animation: fadeIn 0.6s ease-in;
}
</style>
