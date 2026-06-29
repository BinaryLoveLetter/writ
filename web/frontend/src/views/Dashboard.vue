<template>
  <div class="dashboard">
    <DashboardHeroActions
      @navigate="navigateTo"
      @open-quick-generate="showQuickGenerate = true"
      @preview-example="previewExampleData"
    />

    <ProductWorkspace
      :novels="workspaceNovels"
      @open-novel="openNovel"
      @open-editor="openEditor"
      @start-generation="startGenerate"
      @open-readiness="openNovelReadiness"
      @open-narrative="openNovelNarrative"
      @open-tasks="openNovelTasks"
      @open-export="openNovel"
      @open-references="openReferences"
    />

    <DashboardWordStatsCard
      :total-words="stats.totalWords"
      :show-detail="showWordsDetail"
      :novel-word-details="novelWordDetails"
      @toggle-detail="showWordsDetail = !showWordsDetail"
      @open-novel="openNovel"
    />

    <DashboardRecentActivity
      :recent-novels="recentNovels"
      :recent-refs="recentRefs"
      :novels-loading="novelsLoading"
      @open-novel="openNovel"
      @open-editor="openEditor"
      @open-references="navigateTo('/references')"
    />

    <DashboardModalsHost
      v-model:generate-novel-id="generateNovelId"
      v-model:quick-gen-step="quickGenStep"
      v-model:show-example-preview="showExamplePreview"
      v-model:show-quick-generate="showQuickGenerate"
      :example-preview="examplePreview"
      :recent-novels="recentNovels"
      :quick-novel="quickNovel"
      :preset-genres="presetGenres"
      @confirm-example-import="confirmExampleImport"
      @create-and-generate="createAndGenerate"
      @generate-success="onGenerateSuccess"
      @start-generate="startGenerate"
      @update-quick-novel-field="updateQuickNovelField"
      @toggle-genre="toggleQuickGenre"
    />
  </div>
</template>

<script setup>
import DashboardHeroActions from "../components/dashboard/DashboardHeroActions.vue";
import DashboardModalsHost from "../components/dashboard/DashboardModalsHost.vue";
import DashboardRecentActivity from "../components/dashboard/DashboardRecentActivity.vue";
import DashboardWordStatsCard from "../components/dashboard/DashboardWordStatsCard.vue";
import ProductWorkspace from "../components/ProductWorkspace.vue";
import { useDashboardPage } from "../composables/useDashboardPage";

const {
  confirmExampleImport,
  createAndGenerate,
  examplePreview,
  generateNovelId,
  navigateTo,
  novelWordDetails,
  novelsLoading,
  onGenerateSuccess,
  openEditor,
  openNovel,
  openNovelNarrative,
  openNovelReadiness,
  openNovelTasks,
  openReferences,
  presetGenres,
  previewExampleData,
  quickGenStep,
  quickNovel,
  recentNovels,
  recentRefs,
  showExamplePreview,
  showQuickGenerate,
  showWordsDetail,
  startGenerate,
  stats,
  toggleQuickGenre,
  updateQuickNovelField,
  workspaceNovels,
} = useDashboardPage();
</script>

<style scoped>
.dashboard {
  animation: fadeInUp 0.6s ease-in;
}
</style>
