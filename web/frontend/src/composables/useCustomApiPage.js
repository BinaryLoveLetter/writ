import { computed, onMounted, ref } from "vue";
import { useApiConfigStore } from "../stores/apiConfig";
import {
  appendEmptySlot,
  applyProviderPresetAt,
  buildConnectionTestPayload,
  buildCrossProviderPayload,
  buildSaveConfigPayload,
  configFromResponse,
  createConnectionFailureResult,
  createDefaultConfig,
  createDefaultParallelInfo,
  createEmptySlot,
  createEmptyTestResult,
  customApiResponseData,
  detectProviderFromUrl,
  normalizeCustomApiConfig,
  parallelInfoFromResponse,
  quickFillConfig,
  removeSlotAt,
  totalSlotThroughput,
  updateConfigField as updateConfigValue,
  validApiKeySlots,
  validSlotCount as countValidSlots,
} from "../utils/customApiConfig";
import axios from "../utils/axios";
import { showToast } from "../utils/toast";

export function useCustomApiPage() {
  const apiConfigStore = useApiConfigStore();

  const providers = computed(() => apiConfigStore.providers);
  const loadingProviders = computed(() => apiConfigStore.loading);

  const config = ref(createDefaultConfig());

  const showKey = ref(false);
  const showMultiKeys = ref(false);
  const testing = ref(false);
  const detectedProvider = ref("unknown");
  const testResult = ref(createEmptyTestResult());

  const slotList = ref([createEmptySlot()]);
  const parallelInfo = ref(createDefaultParallelInfo());

  const totalThroughput = computed(() => totalSlotThroughput(slotList.value));
  const validSlotCount = computed(() => countValidSlots(slotList.value));

  onMounted(() => {
    apiConfigStore.fetchProviders();
    loadCurrentConfig();
    loadParallelInfo();
  });

  async function loadCurrentConfig() {
    try {
      const res = await axios.get("/config/");
      if (res.data.success) {
        config.value = configFromResponse(res.data);
      }
    } catch (e) {
      console.error("加载配置失败:", e);
      showToast("加载配置失败", "warning");
    }
  }

  async function loadParallelInfo() {
    try {
      const res = await axios.get("/config/parallel-info");
      if (res.data.success) {
        parallelInfo.value = parallelInfoFromResponse(res.data);
      }
    } catch (e) {
      console.error("加载并行信息失败:", e);
      showToast("加载并行信息失败", "warning");
    }
  }

  function autoDetectProvider() {
    config.value = normalizeCustomApiConfig(config.value);
    detectedProvider.value = detectProviderFromUrl(config.value.base_url);
  }

  async function testConnection() {
    if (!config.value.base_url || !config.value.api_key) {
      showToast("请填写API URL和API Key", "warning");
      return;
    }

    testing.value = true;
    testResult.value = createEmptyTestResult();

    try {
      const result = await apiConfigStore.testConnection(
        buildConnectionTestPayload(config.value),
      );

      testResult.value = result;

      if (result.success) {
        showToast("连接测试成功！", "success");
      } else {
        showToast(result.message, "error");
      }
    } catch (error) {
      console.error("测试失败:", error);
      testResult.value = createConnectionFailureResult();
      showToast("测试失败", "error");
    } finally {
      testing.value = false;
    }
  }

  async function saveConfig() {
    if (!config.value.api_key) {
      showToast("请填写API Key", "warning");
      return;
    }

    try {
      await apiConfigStore.saveConfig(
        buildSaveConfigPayload(config.value, testResult.value.provider),
      );

      showToast("配置已保存并即时生效！", "success");
    } catch (error) {
      console.error("保存失败:", error);
      const detail = error.response?.data?.detail;
      const message =
        typeof detail === "string"
          ? detail
          : detail?.message || "请检查管理员权限和配置内容";
      showToast(`保存失败: ${message}`, "error");
    }
  }

  function selectModel(model) {
    config.value.model = model;
  }

  function updateConfigField({ field, value }) {
    config.value = updateConfigValue(config.value, field, value);
  }

  function quickFill(provider) {
    config.value = quickFillConfig(config.value, provider);
    autoDetectProvider();
    showToast(`已填充 ${provider.name} 的配置`, "info");
  }

  function addSlot() {
    slotList.value = appendEmptySlot(slotList.value);
  }

  function removeSlot(index) {
    slotList.value = removeSlotAt(slotList.value, index);
  }

  function onProviderChange(index) {
    slotList.value = applyProviderPresetAt(slotList.value, index);
  }

  async function saveCrossProviderConfig() {
    const validSlots = validApiKeySlots(slotList.value);
    if (validSlots.length === 0) {
      showToast("请至少填写一个API Key", "warning");
      return;
    }

    try {
      const res = await axios.post(
        "/config/cross-provider",
        buildCrossProviderPayload(validSlots),
      );
      if (res.data.success) {
        const saveData = customApiResponseData(res.data);
        showToast(saveData.message || "配置保存成功", "success");
        loadParallelInfo();
      }
    } catch (error) {
      showToast(
        "保存配置失败: " + (error.response?.data?.detail || "未知错误"),
        "error",
      );
    }
  }

  return {
    addSlot,
    autoDetectProvider,
    config,
    detectedProvider,
    loadingProviders,
    onProviderChange,
    parallelInfo,
    providers,
    quickFill,
    removeSlot,
    saveConfig,
    saveCrossProviderConfig,
    selectModel,
    showKey,
    showMultiKeys,
    slotList,
    testConnection,
    testResult,
    testing,
    totalThroughput,
    updateConfigField,
    validSlotCount,
  };
}
