/* eslint-disable no-console */
import { computed, onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { useNovelStore } from "../stores/novel";
import { usePresetStore } from "../stores/preset";
import { useReferenceStore } from "../stores/reference";
import { GENRE_LIST } from "../utils/constants";
import {
  applyNovelStatsToNovels,
  dashboardResponseData,
  examplePreviewData,
  formatDashboardTotalWords,
  normalizeNovelStats,
  quickNovelPayload,
  resetQuickNovel,
  resolveCreatedNovelId,
  toggleGenreSelection,
  workspaceNovelsWithStats,
} from "../utils/dashboardView";
import axios from "../utils/axios";
import { showToast } from "../utils/toast";
import { useConfirm } from "./useConfirm";

export function useDashboardPage() {
  const router = useRouter();
  const novelStore = useNovelStore();
  const referenceStore = useReferenceStore();
  const presetStore = usePresetStore();
  const { confirm } = useConfirm();

  const stats = ref({ totalWords: 0 });
  const recentNovels = ref([]);
  const recentRefs = ref([]);
  const showQuickGenerate = ref(false);
  const generateNovelId = ref(null);
  const quickGenStep = ref("select");
  const quickNovel = ref({ title: "", author: "", genres: [] });
  const showWordsDetail = ref(false);
  const novelWordDetails = ref([]);
  const examplePreview = ref(null);
  const showExamplePreview = ref(false);

  const novelsLoading = computed(() => novelStore.loading);

  const presetGenres = computed(() => {
    const genres = presetStore.genres;
    if (genres && Object.keys(genres).length > 0) {
      return Object.keys(genres);
    }
    return GENRE_LIST.map((g) => g.label);
  });

  const workspaceNovels = computed(() =>
    workspaceNovelsWithStats(recentNovels.value, novelWordDetails.value),
  );

  onMounted(() => {
    loadDashboard();
  });

  async function loadDashboard() {
    try {
      const [, , statsRes] = await Promise.all([
        novelStore.fetchNovels(),
        referenceStore.fetchReferences(),
        axios.get("/novels/stats/summary"),
      ]);

      const refs = referenceStore.references;
      const novelStats = dashboardResponseData(statsRes?.data, []);

      recentNovels.value = novelStore.novels.slice(0, 5);
      recentRefs.value = refs.slice(0, 5);

      const { totalWords, details } = normalizeNovelStats(novelStats);

      applyNovelStatsToNovels(novelStore.novels, novelStats);

      novelWordDetails.value = details;
      stats.value = {
        totalWords: formatDashboardTotalWords(totalWords),
      };
    } catch (error) {
      console.error("加载仪表盘失败:", error);
      showToast("加载仪表盘失败，请刷新重试", "error");
    }
  }

  function openNovel(novelId) {
    router.push(`/novels/${novelId}`);
  }

  function navigateTo(path) {
    router.push(path);
  }

  function openNovelTasks(novelId) {
    router.push({ path: `/novels/${novelId}`, hash: "#section-tasks" });
  }

  function openNovelReadiness(novelId) {
    router.push({ path: `/novels/${novelId}`, hash: "#section-readiness" });
  }

  function openNovelNarrative(novelId) {
    router.push({ path: `/novels/${novelId}`, hash: "#section-narrative" });
  }

  function openReferences() {
    router.push({ path: "/references", query: { open: "diagnostics" } });
  }

  function openEditor(novelId) {
    router.push({ path: "/editor", query: { novel_id: novelId } });
  }

  function startGenerate(novelId) {
    showQuickGenerate.value = false;
    generateNovelId.value = novelId;
  }

  function toggleQuickGenre(genre) {
    quickNovel.value.genres = toggleGenreSelection(
      quickNovel.value.genres,
      genre,
    );
  }

  function updateQuickNovelField(field, value) {
    quickNovel.value[field] = value;
  }

  async function previewExampleData() {
    try {
      const res = await axios.get("/examples/preview");
      if (res.data.success) {
        examplePreview.value = examplePreviewData(res.data);
        showExamplePreview.value = true;
      }
    } catch {
      showToast("预览失败", "error");
    }
  }

  async function importExampleData() {
    const ok = await confirm(
      "确定要导入示例小说数据吗？这将创建一部示例小说用于体验功能。",
      { title: "导入示例数据" },
    );
    if (!ok) return;
    try {
      const res = await axios.post("/examples/import");
      const data = dashboardResponseData(res.data);
      if (res.data.success) {
        showToast(
          `示例数据导入成功！创建了 ${data.count || 1} 部小说`,
          "success",
        );
        await loadDashboard();
      }
    } catch (error) {
      showToast(
        "导入失败: " + (error.response?.data?.detail || "未知错误"),
        "error",
      );
    }
  }

  function confirmExampleImport() {
    importExampleData();
    showExamplePreview.value = false;
  }

  async function createAndGenerate() {
    if (!quickNovel.value.title.trim()) return;

    try {
      const res = await novelStore.createNovel(
        quickNovelPayload(quickNovel.value),
      );

      const novelId = resolveCreatedNovelId(res);
      if (!novelId) {
        showToast("小说创建成功但未获取到ID，请手动选择", "warning");
        showQuickGenerate.value = false;
        quickGenStep.value = "select";
        loadDashboard();
        return;
      }

      showQuickGenerate.value = false;
      quickNovel.value = resetQuickNovel();
      quickGenStep.value = "select";
      generateNovelId.value = novelId;
      loadDashboard();
    } catch (error) {
      console.error("创建小说失败:", error);
      const msg = error.response?.data?.detail || error.message || "未知错误";
      showToast("创建失败: " + msg, "error");
    }
  }

  function onGenerateSuccess() {
    generateNovelId.value = null;
    loadDashboard();
  }

  return {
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
  };
}
