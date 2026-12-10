<template>
  <div class="novels-page">
    <!-- 页面头部 -->
    <NovelPageHeader @create="showCreateDialog = true" />

    <!-- 小说浏览状态 -->
    <NovelBrowseState
      :loading="loading"
      :novels="novels"
      @create="showCreateDialog = true"
      @delete="confirmDelete"
      @edit="editNovel"
      @view="viewNovel"
    />

    <NovelDialogsHost
      v-model:show-create-dialog="showCreateDialog"
      v-model:show-delete-dialog="showDeleteDialog"
      v-model:show-edit-dialog="showEditDialog"
      :create-form="createForm"
      :current-novel="currentNovel"
      :custom-edit-genre="customEditGenre"
      :custom-genre="customGenre"
      :delete-target="deleteTarget"
      :dialog-save-error="dialogSaveError"
      :preset-genres="presetGenres"
      :quick-setup-data="quickSetupData"
      :selected-variant="selectedVariant"
      :variant-loading="variantLoading"
      :variants="variants"
      @add-custom-edit-genre="addCustomEditGenre"
      @add-custom-genre="addCustomGenre"
      @cancel-delete="showDeleteDialog = false"
      @close="closeDialog"
      @confirm-delete="deleteNovel"
      @create="createNovel"
      @generate-variants="generateVariants"
      @quick-setup="applyQuickSetup"
      @remove-edit-genre="removeEditGenre"
      @remove-genre="removeGenre"
      @save="updateNovel"
      @select-variant="selectVariant"
      @toggle-edit-genre="toggleEditGenre"
      @toggle-genre="toggleGenre"
      @update-create-field="updateCreateField"
      @update-custom-edit-genre="customEditGenre = $event"
      @update-custom-genre="customGenre = $event"
      @update-novel-field="updateCurrentNovelField"
    />
  </div>
</template>

<script setup>
import NovelBrowseState from "../components/novels/NovelBrowseState.vue";
import NovelDialogsHost from "../components/novels/NovelDialogsHost.vue";
import NovelPageHeader from "../components/novels/NovelPageHeader.vue";
import { useNovelsPage } from "../composables/useNovelsPage";

const {
  showCreateDialog,
  showEditDialog,
  showDeleteDialog,
  currentNovel,
  deleteTarget,
  quickSetupData,
  variantLoading,
  variants,
  selectedVariant,
  dialogSaveError,
  createForm,
  customGenre,
  customEditGenre,
  applyQuickSetup,
  generateVariants,
  selectVariant,
  updateCreateField,
  updateCurrentNovelField,
  createNovel,
  toggleGenre,
  addCustomGenre,
  removeGenre,
  toggleEditGenre,
  addCustomEditGenre,
  removeEditGenre,
  editNovel,
  updateNovel,
  confirmDelete,
  deleteNovel,
  closeDialog,
  loading,
  novels,
  presetGenres,
  viewNovel,
} = useNovelsPage();
</script>

<style scoped>
.novels-page {
  animation: slideUp 0.6s ease-in;
}
</style>
