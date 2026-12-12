export const PROVIDER_PRESETS = {
  deepseek: { model: "deepseek-chat", base_url: "https://api.deepseek.com/v1" },
  openai: { model: "gpt-4o-mini", base_url: "https://api.openai.com/v1" },
  qwen: {
    model: "qwen-plus",
    base_url: "https://dashscope.aliyuncs.com/compatible-mode/v1",
  },
  anthropic: {
    model: "claude-3-haiku-20240307",
    base_url: "https://api.anthropic.com",
  },
  minimax: { model: "MiniMax-M2.7", base_url: "https://api.minimaxi.com/v1" },
  siliconflow: {
    model: "Qwen/Qwen2.5-72B-Instruct",
    base_url: "https://api.siliconflow.cn/v1",
  },
  zhipu: {
    model: "glm-4-flash",
    base_url: "https://open.bigmodel.cn/api/paas/v4",
  },
  moonshot: { model: "moonshot-v1-8k", base_url: "https://api.moonshot.cn/v1" },
};

export function createEmptySlot() {
  return { api_key: "", model: "", base_url: "", provider: "", rate_limit: 10 };
}

export function createDefaultConfig() {
  return {
    base_url: "",
    api_key: "",
    model: "",
  };
}

export function createEmptyTestResult() {
  return {
    success: false,
    message: "",
    provider: null,
    available_models: [],
  };
}

export function createConnectionFailureResult(
  message = "❌ 测试请求失败，请检查网络",
) {
  return {
    ...createEmptyTestResult(),
    message,
  };
}

export function createDefaultParallelInfo() {
  return {
    enabled: false,
    writing_keys: 0,
    writing_throughput: 0,
    cost_report: null,
  };
}

export function buildConnectionTestPayload(config) {
  return {
    api_key: config.api_key,
    base_url: config.base_url,
    model: config.model || undefined,
  };
}

export function buildSaveConfigPayload(config, provider) {
  return {
    api_key: config.api_key,
    base_url: config.base_url,
    model: config.model,
    provider,
  };
}

export function configFromServer(data = {}) {
  return {
    ...createDefaultConfig(),
    base_url: data.base_url || "",
    model: data.model || "",
  };
}

export function customApiResponseData(responseData, fallback = null) {
  return responseData?.data || responseData || fallback;
}

export function configFromResponse(responseData) {
  return configFromServer(customApiResponseData(responseData, {}));
}

export function parallelInfoFromResponse(
  responseData,
  fallback = createDefaultParallelInfo(),
) {
  return {
    ...createDefaultParallelInfo(),
    ...customApiResponseData(responseData, fallback),
  };
}

export function providersFromResponse(responseData) {
  const data = customApiResponseData(responseData, []);
  return Array.isArray(data) ? data : [];
}

export function customApiSuccessResultFromResponse(
  responseData,
  success = responseData?.success ?? true,
) {
  return {
    ...customApiResponseData(responseData, {}),
    success,
  };
}

export function updateConfigField(config, field, value) {
  if (!Object.prototype.hasOwnProperty.call(config, field)) return config;
  return {
    ...config,
    [field]: value,
  };
}

export function quickFillConfig(config, provider = {}) {
  return {
    ...config,
    base_url: provider.url || "",
    model: "",
  };
}

export function normalizeCustomApiConfig(config) {
  const normalized = { ...config };
  const provider = detectProviderFromUrl(normalized.base_url);
  const preset =
    PROVIDER_PRESETS[provider] ||
    (provider === "dashscope" ? PROVIDER_PRESETS.qwen : null);

  if (provider === "deepseek") {
    const base = normalized.base_url.trim().replace(/\/$/, "");
    if (
      base === "https://api.deepseek.com" ||
      base === "http://api.deepseek.com"
    ) {
      normalized.base_url = `${base}/v1`;
    }
  }

  if (preset && !normalized.model) {
    normalized.model = preset.model;
  }
  return normalized;
}

export function detectProviderFromUrl(baseUrl) {
  if (!baseUrl) return "unknown";

  const url = baseUrl.toLowerCase();

  if (url.includes("openai.com")) return "openai";
  if (url.includes("anthropic.com")) return "anthropic";
  if (url.includes("deepseek.com")) return "deepseek";
  if (url.includes("minimax.chat") || url.includes("minimaxi.com")) {
    return "minimax";
  }
  if (url.includes("aliyuncs.com") || url.includes("dashscope")) {
    return "dashscope";
  }
  if (url.includes("siliconflow.cn")) return "siliconflow";
  if (url.includes("bigmodel.cn")) return "zhipu";
  if (url.includes("moonshot.cn")) return "moonshot";

  return "custom";
}

export function applyProviderPreset(slot, presets = PROVIDER_PRESETS) {
  const preset = presets[slot.provider];
  if (!preset) return slot;

  slot.model = preset.model;
  slot.base_url = preset.base_url;
  return slot;
}

export function appendEmptySlot(slotList) {
  return [...slotList, createEmptySlot()];
}

export function removeSlotAt(slotList, index) {
  return slotList.filter((_, slotIndex) => slotIndex !== index);
}

export function applyProviderPresetAt(
  slotList,
  index,
  presets = PROVIDER_PRESETS,
) {
  return slotList.map((slot, slotIndex) => {
    if (slotIndex !== index) return slot;
    return applyProviderPreset({ ...slot }, presets);
  });
}

export function validApiKeySlots(slotList) {
  return slotList.filter((slot) => slot.api_key && slot.api_key.trim());
}

export function totalSlotThroughput(slotList) {
  return slotList.reduce((sum, slot) => sum + (slot.rate_limit || 10), 0);
}

export function validSlotCount(slotList) {
  return validApiKeySlots(slotList).length;
}

export function buildCrossProviderPayload(slotList) {
  return {
    slots: validApiKeySlots(slotList).map((slot) => ({
      api_key: slot.api_key.trim(),
      model: slot.model || null,
      base_url: slot.base_url || null,
      provider: slot.provider || null,
      rate_limit: slot.rate_limit || 10,
    })),
    default_rate_limit: 10,
  };
}
