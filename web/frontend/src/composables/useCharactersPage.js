import { computed, onMounted, ref, watch } from "vue";
import axios from "../utils/axios";
import { useConfirm } from "./useConfirm";
import { useCharacterStore } from "../stores/character";
import { useNovelStore } from "../stores/novel";
import { usePresetStore } from "../stores/preset";
import { showToast } from "../utils/toast";
import {
  batchCharactersFromInput,
  batchCharactersPayload,
  characterFormFromCharacter,
  characterTemplatesFromResponse,
  defaultCharacterForm,
  relationshipGraphFromResponse,
  templateOptionsFromPresets,
  templateCharacterPayload,
  updateKnownCharacterField,
} from "../utils/charactersPage";

export function useCharactersPage(route) {
  const characterStore = useCharacterStore();
  const presetStore = usePresetStore();
  const novelStore = useNovelStore();
  const { confirm } = useConfirm();

  const selectedNovelId = ref("");
  const showDialog = ref(false);
  const showTemplateDialog = ref(false);
  const showRelationshipGraph = ref(false);
  const characterTemplates = ref([]);
  const templateChar = ref({ name: "", template_key: "" });
  const relNodes = ref([]);
  const relLinks = ref([]);
  const isEditing = ref(false);
  const editingId = ref(null);
  const formData = ref(defaultCharacterForm());

  const novelId = computed(
    () => route.query.novel_id || selectedNovelId.value || "",
  );

  onMounted(() => {
    novelStore.fetchNovels();
    if (novelId.value) {
      characterStore.fetchCharacters(novelId.value);
    }
  });

  watch(novelId, (newValue) => {
    if (newValue) {
      characterStore.fetchCharacters(newValue);
    }
  });

  watch(showRelationshipGraph, (visible) => {
    if (visible) loadRelationships();
  });

  function openCreateDialog() {
    isEditing.value = false;
    editingId.value = null;
    formData.value = defaultCharacterForm();
    showDialog.value = true;
  }

  function openEditDialog(character) {
    isEditing.value = true;
    editingId.value = character.id;
    formData.value = characterFormFromCharacter(character);
    showDialog.value = true;
  }

  function updateFormField({ field, value }) {
    formData.value = updateKnownCharacterField(formData.value, field, value);
  }

  function updateTemplateField({ field, value }) {
    templateChar.value = updateKnownCharacterField(
      templateChar.value,
      field,
      value,
    );
  }

  async function openTemplateDialog() {
    showTemplateDialog.value = true;
    templateChar.value = { name: "", template_key: "" };
    if (characterTemplates.value.length > 0) return;

    const presets = presetStore.characterTemplates;
    const presetOptions = templateOptionsFromPresets(presets);
    if (presetOptions.length > 0) {
      characterTemplates.value = presetOptions;
      return;
    }

    try {
      const response = await axios.get("/characters/templates/list");
      characterTemplates.value = characterTemplatesFromResponse(response.data);
    } catch {
      showToast("加载模板失败", "error");
    }
  }

  async function createFromTemplate() {
    if (!templateChar.value.name || !templateChar.value.template_key) return;

    try {
      await axios.post(
        "/characters/from-template",
        templateCharacterPayload(templateChar.value, novelId.value),
      );
      showToast("角色创建成功", "success");
      showTemplateDialog.value = false;
      characterStore.fetchCharacters(novelId.value);
    } catch (error) {
      showToast(
        "创建失败: " + (error.response?.data?.detail || "未知错误"),
        "error",
      );
    }
  }

  async function batchCreateCharacters() {
    const input = prompt(
      "批量创建角色，每行一个名字（格式：名字,类型，例如：李明,配角）",
    );
    if (!input || !input.trim()) return;

    const characters = batchCharactersFromInput(input, novelId.value);
    if (characters.length === 0) return;

    try {
      const response = await axios.post(
        "/characters/batch",
        batchCharactersPayload(characters, novelId.value),
      );
      if (response.data.success) {
        showToast(`成功创建 ${characters.length} 个角色`, "success");
        characterStore.fetchCharacters(novelId.value);
      }
    } catch (error) {
      showToast(
        "批量创建失败: " + (error.response?.data?.detail || "未知错误"),
        "error",
      );
    }
  }

  async function loadRelationships() {
    try {
      const response = await axios.get(
        `/characters/relationships/${novelId.value}`,
      );
      const graph = relationshipGraphFromResponse(response.data);
      relNodes.value = graph.nodes;
      relLinks.value = graph.links;
    } catch {
      showToast("加载关系图失败", "error");
    }
  }

  async function createCharacter() {
    if (!formData.value.name) {
      showToast("请输入角色姓名", "warning");
      return;
    }

    try {
      await characterStore.createCharacter(novelId.value, formData.value);
      showDialog.value = false;
      showToast("角色创建成功！", "success");
    } catch (error) {
      showToast(
        "创建失败: " +
          (error.response?.data?.detail || error.message || "请重试"),
        "error",
      );
    }
  }

  async function updateCharacter() {
    if (!formData.value.name) {
      showToast("请输入角色姓名", "warning");
      return;
    }

    try {
      await characterStore.updateCharacter(editingId.value, formData.value);
      showDialog.value = false;
      showToast("角色已更新", "success");
    } catch {
      showToast("更新失败，请重试", "error");
    }
  }

  async function deleteCharacter(character) {
    const ok = await confirm(`确定要删除角色「${character.name}」吗？`, {
      title: "删除角色",
      type: "danger",
    });
    if (!ok) return;

    try {
      await characterStore.deleteCharacter(character.id, novelId.value);
      showToast("角色已删除", "success");
    } catch {
      showToast("删除失败", "error");
    }
  }

  return {
    characterStore,
    novelStore,
    selectedNovelId,
    showDialog,
    showTemplateDialog,
    showRelationshipGraph,
    characterTemplates,
    templateChar,
    relNodes,
    relLinks,
    isEditing,
    formData,
    novelId,
    batchCreateCharacters,
    createCharacter,
    createFromTemplate,
    deleteCharacter,
    openCreateDialog,
    openEditDialog,
    openTemplateDialog,
    updateCharacter,
    updateFormField,
    updateTemplateField,
  };
}
