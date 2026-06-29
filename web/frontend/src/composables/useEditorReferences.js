import { ref } from "vue";
import axios from "../utils/axios";
import {
  nextSelectedReferenceIds,
  referencesFromSmartSearch,
  referenceSmartSearchPayload,
  referencesWithStyleNotes,
} from "../utils/editorReferences";
import { showToast } from "../utils/toast";

export function useEditorReferences(novelStore) {
  const showRefSelector = ref(false);
  const availableRefs = ref([]);
  const selectedRefIds = ref([]);
  const refLoading = ref(false);

  async function loadAvailableRefs() {
    refLoading.value = true;
    try {
      const genre = novelStore.currentNovel?.genre || "";
      const res = await axios.post(
        "/references/smart-search",
        referenceSmartSearchPayload(genre),
      );
      availableRefs.value = referencesWithStyleNotes(
        referencesFromSmartSearch(res.data),
      );
    } catch (e) {
      console.error("加载参考库失败:", e);
      showToast("加载参考库失败", "warning");
      availableRefs.value = [];
    } finally {
      refLoading.value = false;
    }
  }

  function toggleRef(refId) {
    const nextState = nextSelectedReferenceIds({
      selectedIds: selectedRefIds.value,
      refId,
    });
    if (nextState.exceeded) {
      showToast("最多选择3本参考小说", "warning");
      return;
    }
    selectedRefIds.value = nextState.selectedIds;
  }

  return {
    showRefSelector,
    availableRefs,
    selectedRefIds,
    refLoading,
    loadAvailableRefs,
    toggleRef,
  };
}
