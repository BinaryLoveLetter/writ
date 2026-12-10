import { computed, ref, watch } from "vue";
import {
  nextSelectedReferenceIds,
  referenceSettingsForNovel,
} from "../utils/editorReferences";
import { showToast } from "../utils/toast";
import { useReferenceCandidates } from "./useReferenceCandidates";

export function useEditorReferences(novelStore) {
  const showRefSelector = ref(false);
  const selectedRefIds = ref([]);
  const referenceMode = ref("auto");
  const savedSettings = ref("");
  const referenceSaving = ref(false);
  const referenceSaveError = ref("");
  let novelVersion = 0;
  let pendingSave = null;
  const candidates = useReferenceCandidates({
    getGenre: () => novelStore.currentNovel?.genre,
    enabled: () => referenceMode.value === "manual",
  });
  const currentSettings = computed(() =>
    referenceSettingsForNovel({
      reference_mode: referenceMode.value,
      reference_ids: selectedRefIds.value,
    }),
  );
  const referenceDirty = computed(
    () => JSON.stringify(currentSettings.value) !== savedSettings.value,
  );

  watch(
    () => novelStore.currentNovel,
    (novel) => {
      novelVersion++;
      const settings = referenceSettingsForNovel(novel);
      selectedRefIds.value = settings.reference_ids;
      referenceMode.value = settings.reference_mode;
      savedSettings.value = JSON.stringify(settings);
      referenceSaveError.value = "";
      referenceSaving.value = false;
      candidates.resetCandidates();
    },
    { immediate: true, flush: "sync" },
  );

  async function saveReferenceSettings() {
    if (pendingSave?.version === novelVersion) return pendingSave.promise;
    if (!referenceDirty.value) return true;
    const novelId = novelStore.currentNovel?.id;
    if (!novelId) {
      referenceSaveError.value = "小说尚未加载，无法保存参考设置";
      return false;
    }
    const settings = currentSettings.value;
    const request = { version: novelVersion, promise: null };
    pendingSave = request;
    request.promise = persistReferenceSettings(novelId, settings, request);
    return request.promise;
  }

  async function persistReferenceSettings(novelId, settings, request) {
    const version = request.version;
    referenceSaving.value = true;
    referenceSaveError.value = "";
    try {
      await novelStore.updateNovel(novelId, settings);
      if (version !== novelVersion) return false;
      Object.assign(novelStore.currentNovel, settings);
      savedSettings.value = JSON.stringify(settings);
      showToast("参考设置已保存，将用于本书后续生成", "success");
      return true;
    } catch (error) {
      if (version !== novelVersion) return false;
      console.error("保存参考设置失败:", error);
      referenceSaveError.value = "参考设置保存失败，请重试；本次未开始生成";
      return false;
    } finally {
      if (version === novelVersion) referenceSaving.value = false;
      if (pendingSave === request) pendingSave = null;
    }
  }

  function toggleRef(refId) {
    if (referenceSaving.value) return;
    const nextState = nextSelectedReferenceIds({
      selectedIds: selectedRefIds.value,
      refId: String(refId).trim(),
    });
    if (nextState.exceeded) {
      showToast("最多选择3本参考小说", "warning");
      return;
    }
    selectedRefIds.value = nextState.selectedIds;
    referenceSaveError.value = "";
  }

  function updateReferenceMode(mode) {
    if (referenceSaving.value || !["auto", "manual", "off"].includes(mode))
      return;
    referenceMode.value = mode;
    referenceSaveError.value = "";
    candidates.loadAvailableRefs();
  }

  return {
    ...candidates,
    showRefSelector,
    selectedRefIds,
    referenceMode,
    referenceDirty,
    referenceSaving,
    referenceSaveError,
    saveReferenceSettings,
    toggleRef,
    updateReferenceMode,
  };
}
