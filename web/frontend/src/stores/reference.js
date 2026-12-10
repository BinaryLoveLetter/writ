import { defineStore } from "pinia";
import { ref } from "vue";
import axios from "../utils/axios";
import { referencePageStateFromResponse } from "../utils/referenceSearchAndStats";

export const useReferenceStore = defineStore("reference", () => {
  const references = ref([]);
  const loading = ref(false);
  const currentPage = ref(1);
  const pageSize = ref(50);
  const totalCount = ref(0);
  const totalPages = ref(0);
  const hasMore = ref(false);

  async function fetchReferences(page = 1, append = false) {
    loading.value = true;
    try {
      const res = await axios.get("/references/", {
        params: { page, page_size: pageSize.value },
      });
      const pageState = referencePageStateFromResponse(res.data, page);

      if (append) {
        references.value = [...references.value, ...pageState.items];
      } else {
        references.value = pageState.items;
      }

      currentPage.value = pageState.currentPage;
      totalCount.value = pageState.totalCount;
      totalPages.value = pageState.totalPages;
      hasMore.value = pageState.hasMore;
    } finally {
      loading.value = false;
    }
  }

  async function loadMore() {
    if (hasMore.value && !loading.value) {
      await fetchReferences(currentPage.value + 1, true);
    }
  }

  async function addReference(data) {
    const res = await axios.post("/references/add-reference", data);
    try {
      await fetchReferences(1);
    } catch {
      /* 添加已成功，刷新失败不影响 */
    }
    return res.data;
  }

  async function deleteReference(id) {
    await axios.delete(`/references/${id}`);
    references.value = references.value.filter((r) => r.id !== id);
    totalCount.value -= 1;
  }

  return {
    references,
    loading,
    currentPage,
    totalCount,
    totalPages,
    hasMore,
    fetchReferences,
    loadMore,
    addReference,
    deleteReference,
  };
});
