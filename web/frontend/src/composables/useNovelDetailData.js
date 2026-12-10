import { computed, ref } from "vue";
import axios from "../utils/axios";
import {
  genreArrayFromNovel,
  novelDetailResponseData,
  novelHealthLevel,
} from "../utils/novelDetailData";
import { showToast } from "../utils/toast";

export function useNovelDetailData({
  novelId,
  novel,
  router,
  novelStore,
  chapterStore,
  characterStore,
  confirm,
  loadForeshadows,
}) {
  const healthData = ref(null);

  const healthLevel = computed(() => novelHealthLevel(healthData.value));

  async function loadNovelDetail() {
    if (!novelId.value) {
      console.error("小说ID不存在");
      showToast("无效的小说ID", "error");
      return;
    }

    try {
      const n = await novelStore.fetchNovelById(novelId.value);
      if (n && n.genre && typeof n.genre === "string") {
        novelStore.currentNovel.genreArray = genreArrayFromNovel(n);
      }
      await chapterStore.fetchChapters(novelId.value);
      await characterStore.fetchCharacters(novelId.value);
      await loadForeshadows();
      await loadHealthData();
    } catch (error) {
      showToast(
        "加载失败: " + (error.response?.data?.detail || error.message),
        "error",
      );
    }
  }

  async function deleteNovel() {
    if (!novel.value) return;
    const ok = await confirm(
      `确定要删除"${novel.value.title}"吗？此操作不可恢复！`,
      { title: "删除小说", type: "danger" },
    );
    if (!ok) {
      return;
    }

    try {
      await novelStore.deleteNovel(novelId.value);
      showToast("小说已删除", "success");
      router.push("/novels");
    } catch (error) {
      console.error("删除失败:", error);
      showToast("删除失败", "error");
    }
  }

  async function loadHealthData() {
    try {
      const res = await axios.get(`/novels/health/${novelId.value}`);
      healthData.value = novelDetailResponseData(res.data);
    } catch (error) {
      console.error("加载健康度失败:", error);
      showToast("加载健康度数据失败", "warning");
    }
  }

  return {
    healthData,
    healthLevel,
    loadNovelDetail,
    deleteNovel,
    loadHealthData,
  };
}
