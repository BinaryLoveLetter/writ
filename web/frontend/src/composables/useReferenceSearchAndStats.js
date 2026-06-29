import { ref } from "vue";
import axios from "../utils/axios";
import {
  genreFilterPath,
  genreOptionsFromResponse,
  referenceListFromResponseData,
  referenceStatsFromResponse,
  semanticSearchPayload,
  semanticSearchStateFromResponse,
  smartSearchPayload,
  storageStatsFromResponse,
  vectorIndexStatsFromResponse,
  watchFolderPathFromResponse,
} from "../utils/referenceSearchAndStats";
import { showToast } from "../utils/toast";

export function useReferenceSearchAndStats(referenceStore) {
  const searchQuery = ref("");
  const refStats = ref(null);
  const storageStats = ref(null);
  const watchFolderPath = ref("");
  const semanticSearching = ref(false);
  const genreOptions = ref([]);
  const selectedGenre = ref("");
  const buildingIndex = ref(false);
  const vectorIndexStats = ref(null);
  const showDiagnostics = ref(false);

  let searchTimer = null;

  async function handleSearch() {
    if (searchTimer) clearTimeout(searchTimer);

    searchTimer = setTimeout(async () => {
      if (!searchQuery.value.trim()) {
        referenceStore.fetchReferences();
        return;
      }

      try {
        const response = await axios.post(
          "/references/smart-search",
          smartSearchPayload(searchQuery.value),
        );
        const searchData = referenceListFromResponseData(response.data);
        referenceStore.references = searchData;
        showToast(`找到 ${searchData?.length || 0} 个相关参考`, "success");
      } catch (error) {
        // eslint-disable-next-line no-console
        console.error("搜索失败:", error);
        showToast("搜索失败", "error");
      }
    }, 500);
  }

  async function loadPopular() {
    try {
      const response = await axios.get("/references/popular?limit=20");
      referenceStore.references = referenceListFromResponseData(response.data);
      showToast("已加载热门参考", "success");
    } catch {
      showToast("加载失败", "error");
    }
  }

  async function loadRefStats() {
    try {
      const { data } = await axios.get("/references/stats");
      if (data.success) refStats.value = referenceStatsFromResponse(data);
    } catch {
      showToast("加载统计信息失败", "warning");
    }
  }

  async function loadStorageStats() {
    try {
      const { data } = await axios.get("/references/storage-stats");
      if (data.success) storageStats.value = storageStatsFromResponse(data);
    } catch {
      showToast("加载存储统计失败", "warning");
    }
  }

  async function loadWatchFolderPath() {
    try {
      const { data } = await axios.get("/references/watch-folder-path");
      if (data.success)
        watchFolderPath.value = watchFolderPathFromResponse(data);
    } catch {
      showToast("加载监听路径失败", "warning");
    }
  }

  async function loadGenreTaxonomy() {
    try {
      const { data } = await axios.get("/references/genre-taxonomy");
      if (data.success) {
        genreOptions.value = genreOptionsFromResponse(data);
      }
    } catch (error) {
      // eslint-disable-next-line no-console
      console.warn("加载题材分类失败:", error);
    }
  }

  async function semanticSearch() {
    if (!searchQuery.value.trim()) return;
    semanticSearching.value = true;
    try {
      const { data } = await axios.post(
        "/references/semantic-search",
        semanticSearchPayload(searchQuery.value),
      );
      if (data.success) {
        const searchState = semanticSearchStateFromResponse(data);
        referenceStore.references = searchState.references;
        if (searchState.degradedToKeyword) {
          showToast(
            `语义检索不可用，已降级关键词搜索：${searchState.resultCount} 条结果`,
            "warning",
          );
          return;
        }
        showToast(`语义搜索找到 ${searchState.resultCount} 条结果`, "success");
      }
    } catch (error) {
      showToast(
        "语义搜索失败: " + (error.response?.data?.detail || "未知错误"),
        "error",
      );
    } finally {
      semanticSearching.value = false;
    }
  }

  async function filterByGenre() {
    if (!selectedGenre.value) {
      referenceStore.fetchReferences();
      return;
    }
    try {
      const { data } = await axios.get(genreFilterPath(selectedGenre.value));
      if (data.success) {
        referenceStore.references = referenceListFromResponseData(data);
      }
    } catch {
      showToast("筛选失败", "error");
    }
  }

  async function buildVectorIndex() {
    buildingIndex.value = true;
    try {
      const { data } = await axios.post(
        "/references/build-vector-index",
        null,
        {
          timeout: 600000,
        },
      );
      if (data.success) {
        showToast("向量索引构建完成", "success");
        loadVectorIndexStats();
      }
    } catch (error) {
      showToast(
        "向量索引构建失败: " + (error.response?.data?.detail || "未知错误"),
        "error",
      );
    } finally {
      buildingIndex.value = false;
    }
  }

  async function loadVectorIndexStats() {
    try {
      const { data } = await axios.get("/references/vector-index-stats");
      if (data.success) {
        vectorIndexStats.value = vectorIndexStatsFromResponse(data);
      }
    } catch {
      showToast("加载向量索引统计失败", "warning");
    }
  }

  function clearSearchTimer() {
    if (searchTimer) {
      clearTimeout(searchTimer);
      searchTimer = null;
    }
  }

  return {
    searchQuery,
    refStats,
    storageStats,
    watchFolderPath,
    semanticSearching,
    genreOptions,
    selectedGenre,
    buildingIndex,
    vectorIndexStats,
    showDiagnostics,
    handleSearch,
    loadPopular,
    loadRefStats,
    loadStorageStats,
    loadWatchFolderPath,
    loadGenreTaxonomy,
    semanticSearch,
    filterByGenre,
    buildVectorIndex,
    loadVectorIndexStats,
    clearSearchTimer,
  };
}
