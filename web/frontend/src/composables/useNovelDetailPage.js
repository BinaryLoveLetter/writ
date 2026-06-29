import { computed, onMounted, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { useChapterStore } from "../stores/chapter";
import { useCharacterStore } from "../stores/character";
import { useNovelStore } from "../stores/novel";
import { usePresetStore } from "../stores/preset";
import { useConfirm } from "./useConfirm";
import { useNovelChapterOutlines } from "./useNovelChapterOutlines";
import { useNovelDetailData } from "./useNovelDetailData";
import { useNovelForeshadows } from "./useNovelForeshadows";
import { useNovelGenerationExport } from "./useNovelGenerationExport";

export function useNovelDetailPage() {
  const route = useRoute();
  const router = useRouter();
  const novelStore = useNovelStore();
  const chapterStore = useChapterStore();
  const characterStore = useCharacterStore();
  const presetStore = usePresetStore();
  const { confirm } = useConfirm();

  const novelId = computed(() => route.params.id);
  const novel = computed(() => novelStore.currentNovel);
  const chapters = computed(() => chapterStore.chapters);
  const characters = computed(() => characterStore.characters);
  const showFullGenerator = ref(false);

  const totalWords = computed(() => {
    return chapters.value.reduce((sum, ch) => sum + (ch.word_count || 0), 0);
  });

  const {
    foreshadows,
    urgentForeshadows,
    showForeshadowDialog,
    newForeshadow,
    loadForeshadows,
    createForeshadow,
    updateNewForeshadowField,
    resolveForeshadow,
    foreshadowStatusText,
  } = useNovelForeshadows({
    novelId,
    chapters,
  });

  const {
    healthData,
    healthLevel,
    loadNovelDetail,
    deleteNovel,
    loadHealthData,
  } = useNovelDetailData({
    novelId,
    novel,
    router,
    novelStore,
    chapterStore,
    characterStore,
    confirm,
    loadForeshadows,
  });

  const {
    activeTab,
    chapterDisplayCount,
    displayedChapters,
    outlines,
    openChapter,
    openChapterByNumber,
    editChapter,
    createNewChapter,
    deleteChapter,
    loadOutlines,
    addOutlineRow,
    updateOutlineField,
    saveOutline,
    deleteOutline,
  } = useNovelChapterOutlines({
    novelId,
    router,
    chapters,
    chapterStore,
    confirm,
    loadNovelDetail,
  });

  const {
    generatingChapter,
    exportingNovel,
    generateNextChapter,
    exportNovel,
  } = useNovelGenerationExport({
    novelId,
    novel,
    chapters,
    characters,
    chapterStore,
    presetStore,
    confirm,
    enterEditor,
    loadNovelDetail,
  });

  function enterEditor() {
    router.push({
      path: "/editor",
      query: { novel_id: novelId.value },
    });
  }

  function editNovel() {
    router.push({
      path: "/editor",
      query: { novel_id: novelId.value },
    });
  }

  function scrollToSection(section) {
    const el = document.getElementById(`section-${section}`);
    if (el) {
      el.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }

  onMounted(async () => {
    await loadNovelDetail();
    if (route.hash === "#section-tasks") {
      scrollToSection("tasks");
    } else if (route.hash === "#section-readiness") {
      scrollToSection("readiness");
    } else if (route.hash === "#section-narrative") {
      scrollToSection("narrative");
    }
  });

  return {
    activeTab,
    addOutlineRow,
    chapterDisplayCount,
    chapters,
    characters,
    createForeshadow,
    createNewChapter,
    deleteChapter,
    deleteNovel,
    deleteOutline,
    displayedChapters,
    editChapter,
    editNovel,
    enterEditor,
    exportNovel,
    exportingNovel,
    foreshadowStatusText,
    foreshadows,
    generateNextChapter,
    generatingChapter,
    healthData,
    healthLevel,
    loadForeshadows,
    loadHealthData,
    loadNovelDetail,
    loadOutlines,
    newForeshadow,
    novel,
    novelId,
    openChapter,
    openChapterByNumber,
    outlines,
    resolveForeshadow,
    saveOutline,
    scrollToSection,
    showForeshadowDialog,
    showFullGenerator,
    totalWords,
    updateNewForeshadowField,
    updateOutlineField,
    urgentForeshadows,
  };
}
