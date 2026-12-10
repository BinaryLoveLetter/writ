import { ref } from "vue";
import axios from "../utils/axios";
import {
  addTrimmedUnique,
  createNovelPayload,
  defaultCreateForm,
  normalizedGenres,
  removeAt,
  toggleListItem,
  updateNovelPayload,
  variantRequestPayload,
  variantsFromResponse,
} from "../utils/novelDialogs";
import { showToast } from "../utils/toast";
import { referenceSettingsForNovel } from "../utils/editorReferences";

export function useNovelDialogs({ novelStore, presetStore }) {
  const showCreateDialog = ref(false);
  const showEditDialog = ref(false);
  const showDeleteDialog = ref(false);
  const currentNovel = ref({});
  const deleteTarget = ref(null);
  const quickSetupData = ref(null);
  const variantLoading = ref(false);
  const variants = ref([]);
  const selectedVariant = ref(null);
  const dialogSaveError = ref("");

  const createForm = ref(defaultCreateForm());

  const customGenre = ref("");
  const customEditGenre = ref("");

  async function applyQuickSetup() {
    const primaryGenre = createForm.value.genres[0];
    if (!primaryGenre) return;
    try {
      quickSetupData.value = await presetStore.quickSetup(primaryGenre);
      showToast("已获取推荐配置", "success");
    } catch {
      showToast("获取推荐配置失败", "error");
    }
  }

  async function generateVariants() {
    if (!createForm.value.title.trim()) {
      showToast("请先输入标题", "warning");
      return;
    }
    if (createForm.value.genres.length === 0) {
      showToast("请先选择类型", "warning");
      return;
    }
    variantLoading.value = true;
    variants.value = [];
    selectedVariant.value = null;
    try {
      const res = await axios.post(
        "/generator/generate-variants",
        variantRequestPayload(createForm.value),
      );
      variants.value = variantsFromResponse(res.data);
      if (variants.value.length === 0) {
        showToast("未生成变体方案，请重试", "warning");
      }
    } catch {
      showToast("变体方案生成失败，请重试", "error");
    } finally {
      variantLoading.value = false;
    }
  }

  function selectVariant(variant) {
    if (
      selectedVariant.value &&
      selectedVariant.value.variant_id === variant.variant_id
    ) {
      selectedVariant.value = null;
    } else {
      selectedVariant.value = variant;
    }
  }

  function updateCreateField({ field, value }) {
    if (field in createForm.value) {
      createForm.value[field] = value;
    }
  }

  function updateCurrentNovelField({ field, value }) {
    currentNovel.value[field] = value;
  }

  async function createNovel() {
    dialogSaveError.value = "";
    if (!createForm.value.title.trim()) {
      showToast("请输入标题", "warning");
      return;
    }

    if (createForm.value.genres.length === 0) {
      showToast("请至少选择一个类型", "warning");
      return;
    }

    try {
      await novelStore.createNovel(
        createNovelPayload(
          createForm.value,
          quickSetupData.value,
          selectedVariant.value,
        ),
      );
      showCreateDialog.value = false;
      resetCreateForm();
      showToast("小说创建成功！", "success");
    } catch (error) {
      const detail = error.response?.data?.detail;
      dialogSaveError.value =
        "创建失败：" + (typeof detail === "string" ? detail : "请重试");
      showToast(dialogSaveError.value, "error");
    }
  }

  function toggleGenre(genreValue) {
    createForm.value.genres = toggleListItem(
      createForm.value.genres,
      genreValue,
    );
  }

  function addCustomGenre() {
    createForm.value.genres = addTrimmedUnique(
      createForm.value.genres,
      customGenre.value,
    );
    customGenre.value = "";
  }

  function removeGenre(index) {
    createForm.value.genres = removeAt(createForm.value.genres, index);
  }

  function toggleEditGenre(genreValue) {
    currentNovel.value.genres = toggleListItem(
      currentNovel.value.genres || [],
      genreValue,
    );
  }

  function addCustomEditGenre() {
    currentNovel.value.genres = addTrimmedUnique(
      currentNovel.value.genres || [],
      customEditGenre.value,
    );
    customEditGenre.value = "";
  }

  function removeEditGenre(index) {
    currentNovel.value.genres = removeAt(
      currentNovel.value.genres || [],
      index,
    );
  }

  function resetCreateForm() {
    dialogSaveError.value = "";
    createForm.value = defaultCreateForm();
    customGenre.value = "";
    quickSetupData.value = null;
    variants.value = [];
    selectedVariant.value = null;
    variantLoading.value = false;
  }

  function editNovel(novel) {
    dialogSaveError.value = "";
    currentNovel.value = { ...novel, ...referenceSettingsForNovel(novel) };
    currentNovel.value.genres = normalizedGenres(novel.genre);
    showEditDialog.value = true;
  }

  async function updateNovel() {
    dialogSaveError.value = "";
    if (!currentNovel.value.title.trim()) {
      showToast("请输入标题", "warning");
      return;
    }

    if (!currentNovel.value.genres || currentNovel.value.genres.length === 0) {
      showToast("请至少选择一个类型", "warning");
      return;
    }

    try {
      await novelStore.updateNovel(
        currentNovel.value.id,
        updateNovelPayload(currentNovel.value),
      );
      showEditDialog.value = false;
      showToast("小说更新成功！", "success");
    } catch (error) {
      const detail = error.response?.data?.detail;
      dialogSaveError.value =
        "更新失败：" + (typeof detail === "string" ? detail : "请重试");
      showToast(dialogSaveError.value, "error");
    }
  }

  function confirmDelete(novel) {
    deleteTarget.value = novel;
    showDeleteDialog.value = true;
  }

  async function deleteNovel() {
    if (!deleteTarget.value) return;

    try {
      await novelStore.deleteNovel(deleteTarget.value.id);
      showDeleteDialog.value = false;
      deleteTarget.value = null;
      showToast("小说已删除", "success");
    } catch {
      showToast("删除失败，请重试", "error");
    }
  }

  function closeDialog() {
    dialogSaveError.value = "";
    showCreateDialog.value = false;
    showEditDialog.value = false;
    showDeleteDialog.value = false;
    customEditGenre.value = "";
    variants.value = [];
    selectedVariant.value = null;
    variantLoading.value = false;
  }

  return {
    showCreateDialog,
    showEditDialog,
    showDeleteDialog,
    currentNovel,
    deleteTarget,
    quickSetupData,
    variantLoading,
    variants,
    selectedVariant,
    dialogSaveError,
    createForm,
    customGenre,
    customEditGenre,
    applyQuickSetup,
    generateVariants,
    selectVariant,
    updateCreateField,
    updateCurrentNovelField,
    createNovel,
    toggleGenre,
    addCustomGenre,
    removeGenre,
    toggleEditGenre,
    addCustomEditGenre,
    removeEditGenre,
    editNovel,
    updateNovel,
    confirmDelete,
    deleteNovel,
    closeDialog,
  };
}
