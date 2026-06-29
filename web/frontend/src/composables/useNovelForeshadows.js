import { ref } from "vue";
import axios from "../utils/axios";
import {
  createForeshadowPayload,
  defaultForeshadow,
  foreshadowsFromResponse,
  foreshadowStatusText,
  resolveForeshadowPayload,
  urgentForeshadowsParams,
} from "../utils/novelForeshadows";
import { showToast } from "../utils/toast";

export function useNovelForeshadows({ novelId, chapters }) {
  const foreshadows = ref([]);
  const urgentForeshadows = ref([]);
  const showForeshadowDialog = ref(false);
  const newForeshadow = ref(defaultForeshadow());

  async function loadForeshadows() {
    try {
      const [fsRes, urgentRes] = await Promise.all([
        axios.get(`/chapters/foreshadows/${novelId.value}`),
        axios.get(`/chapters/foreshadows-urgent/${novelId.value}`, {
          params: urgentForeshadowsParams(chapters.value),
        }),
      ]);
      foreshadows.value = foreshadowsFromResponse(fsRes.data);
      urgentForeshadows.value = foreshadowsFromResponse(urgentRes.data);
    } catch (error) {
      console.error("加载伏笔失败:", error);
      showToast("加载伏笔数据失败", "warning");
    }
  }

  async function createForeshadow() {
    if (!newForeshadow.value.description.trim()) {
      showToast("请输入伏笔描述", "warning");
      return;
    }
    try {
      await axios.post(
        "/chapters/foreshadows",
        createForeshadowPayload({
          novelId: novelId.value,
          foreshadow: newForeshadow.value,
        }),
      );
      showToast("伏笔已创建", "success");
      showForeshadowDialog.value = false;
      newForeshadow.value = defaultForeshadow();
      await loadForeshadows();
    } catch (error) {
      showToast("创建伏笔失败", "error");
    }
  }

  function updateNewForeshadowField({ field, value }) {
    newForeshadow.value[field] = value;
  }

  async function resolveForeshadow(fs) {
    const currentChapter = chapters.value.length;
    try {
      await axios.put(
        `/chapters/foreshadows/${novelId.value}/${fs.memory_key}`,
        resolveForeshadowPayload(currentChapter),
      );
      showToast("伏笔已标记为回收", "success");
      await loadForeshadows();
    } catch (error) {
      showToast("更新伏笔失败", "error");
    }
  }

  return {
    foreshadows,
    urgentForeshadows,
    showForeshadowDialog,
    newForeshadow,
    loadForeshadows,
    createForeshadow,
    updateNewForeshadowField,
    resolveForeshadow,
    foreshadowStatusText,
  };
}
