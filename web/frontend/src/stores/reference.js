import { defineStore } from "pinia";
import { ref } from "vue";
import axios from "../utils/axios";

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
      const rawData = res.data.data || res.data || {};
      const items = Array.isArray(rawData) ? rawData : rawData.items || [];
      const pagination = rawData.pagination || res.data.pagination || {};

      if (append) {
        references.value = [...references.value, ...items];
      } else {
        references.value = items;
      }

      currentPage.value = pagination.page || page;
      totalCount.value = pagination.total || 0;
      totalPages.value = pagination.total_pages || 0;
      hasMore.value = currentPage.value < totalPages.value;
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

  async function deleteReference(id, novelId) {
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
