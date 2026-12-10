import { onScopeDispose, ref } from "vue";
import axios from "../utils/axios";
import {
  referencesFromSmartSearch,
  referenceSmartSearchPayload,
  referencesWithStyleNotes,
} from "../utils/editorReferences";

export function useReferenceCandidates({ getGenre, enabled }) {
  const availableRefs = ref([]);
  const refLoading = ref(false);
  const refLoadError = ref("");
  let searchVersion = 0;

  function resetCandidates() {
    searchVersion++;
    availableRefs.value = [];
    refLoading.value = false;
    refLoadError.value = "";
  }

  async function loadAvailableRefs() {
    if (!enabled()) {
      resetCandidates();
      return;
    }
    const version = ++searchVersion;
    refLoading.value = true;
    refLoadError.value = "";
    try {
      const res = await axios.post(
        "/references/smart-search",
        referenceSmartSearchPayload(getGenre() || ""),
      );
      if (version !== searchVersion) return;
      availableRefs.value = referencesWithStyleNotes(
        referencesFromSmartSearch(res.data),
      );
    } catch (error) {
      if (version !== searchVersion) return;
      console.error("加载参考库失败:", error);
      availableRefs.value = [];
      refLoadError.value = "参考作品加载失败；已保存的选择不受影响。";
    } finally {
      if (version === searchVersion) refLoading.value = false;
    }
  }

  onScopeDispose(resetCandidates);
  return {
    availableRefs,
    refLoading,
    refLoadError,
    loadAvailableRefs,
    resetCandidates,
  };
}
