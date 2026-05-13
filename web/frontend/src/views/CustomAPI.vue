<template>
  <div class="custom-api-page">
    <h2 class="title-gothic">⚙️ 自定义API配置</h2>

    <div class="api-config-container">
      <!-- API配置表单 -->
      <div class="config-form gothic-card">
        <div class="form-header">
          <h3 class="cinnabar-text" style="margin: 0">🔧 API连接配置</h3>
          <a
            href="https://platform.deepseek.com/api_keys"
            target="_blank"
            class="help-link"
          >
            ❓ 如何获取API密钥？
          </a>
        </div>

        <div class="form-group">
          <label>API URL *</label>
          <input
            v-model="config.base_url"
            class="input-gothic"
            placeholder="例如: https://api.minimax.chat/v1"
            @input="autoDetectProvider"
          />
          <p class="hint">支持OpenAI兼容的API端点</p>
        </div>

        <div class="form-group">
          <label>API Key *</label>
          <div class="input-with-toggle">
            <input
              v-model="config.api_key"
              :type="showKey ? 'text' : 'password'"
              class="input-gothic"
              placeholder="输入您的API密钥"
            />
            <button
              class="toggle-btn"
              :aria-label="showKey ? '隐藏密码' : '显示密码'"
              @click="showKey = !showKey"
            >
              {{ showKey ? "🙈" : "👁️" }}
            </button>
          </div>
        </div>

        <div class="form-group">
          <label>识别的提供商</label>
          <div class="provider-badge" :class="detectedProvider">
            {{ getProviderName(detectedProvider) }}
          </div>
        </div>

        <div v-if="testResult.provider" class="form-group">
          <label>可用模型</label>
          <div class="model-list">
            <span
              v-for="model in testResult.available_models"
              :key="model"
              class="model-tag"
              @click="selectModel(model)"
            >
              {{ model }}
            </span>
          </div>
        </div>

        <div class="form-group">
          <label>选择模型</label>
          <select v-model="config.model" class="input-gothic">
            <option value="">自动选择</option>
            <option
              v-for="model in testResult.available_models"
              :key="model"
              :value="model"
            >
              {{ model }}
            </option>
          </select>
        </div>

        <div class="form-actions">
          <button
            class="btn-gothic"
            :disabled="testing"
            @click="testConnection"
          >
            {{ testing ? "🔄 测试中..." : "🧪 测试连接" }}
          </button>

          <button
            class="btn-gothic"
            style="
              background: var(--jade-green);
              border-color: var(--jade-light);
            "
            @click="saveConfig"
          >
            💾 保存配置
          </button>
        </div>

        <!-- 测试结果 -->
        <div
          v-if="testResult.message"
          class="test-result"
          :class="{ success: testResult.success, error: !testResult.success }"
        >
          <p>{{ testResult.message }}</p>
        </div>
      </div>

      <!-- 支持的提供商列表 -->
      <div class="providers-list gothic-card">
        <h3 class="cinnabar-text" style="margin-bottom: 20px">
          📋 支持的提供商
        </h3>

        <div v-if="loadingProviders" class="loading-small">
          <div class="loading-gothic"></div>
        </div>

        <div v-else class="provider-grid">
          <div
            v-for="provider in providers"
            :key="provider.id"
            class="provider-item"
            @click="quickFill(provider)"
          >
            <div class="provider-icon">{{ getProviderIcon(provider.id) }}</div>
            <div class="provider-info">
              <h4>{{ provider.name }}</h4>
              <p class="provider-url">{{ provider.url || "自定义URL" }}</p>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 多API Key并行配置 -->
    <div class="multi-key-section gothic-card" style="margin-top: 20px">
      <div class="form-header">
        <h3 class="cinnabar-text" style="margin: 0">⚡ 多API Key并行加速</h3>
        <div v-if="parallelInfo.enabled" class="parallel-badge">
          🟢 已启用 · {{ parallelInfo.writing_keys }}个Key ·
          {{ parallelInfo.writing_throughput || 0 }}次/分
        </div>
        <div v-else class="parallel-badge disabled">⚪ 未启用</div>
      </div>

      <p class="hint" style="margin-bottom: 16px">
        支持跨提供商混合并行！DeepSeek + OpenAI + Qwen
        等不同提供商的Key可同时工作，每个Key独立限流。
      </p>

      <div v-if="slotList.length > 0" class="speed-comparison">
        <div class="speed-bar">
          <div class="speed-label">单Key</div>
          <div class="speed-track">
            <div class="speed-fill single" :style="{ width: '10%' }"></div>
          </div>
          <div class="speed-value">10次/分</div>
        </div>
        <div class="speed-bar">
          <div class="speed-label">{{ slotList.length }}Key</div>
          <div class="speed-track">
            <div
              class="speed-fill multi"
              :style="{ width: Math.min(totalThroughput / 2, 100) + '%' }"
            ></div>
          </div>
          <div class="speed-value highlight">{{ totalThroughput }}次/分</div>
        </div>
      </div>

      <div class="slot-list">
        <div v-for="(slot, index) in slotList" :key="index" class="slot-item">
          <div class="slot-header">
            <span class="slot-index">🔑 #{{ index + 1 }}</span>
            <select
              v-model="slot.provider"
              class="input-gothic provider-select"
              @change="onProviderChange(index)"
            >
              <option value="">自定义</option>
              <option value="deepseek">DeepSeek</option>
              <option value="openai">OpenAI</option>
              <option value="qwen">通义千问</option>
              <option value="anthropic">Anthropic</option>
              <option value="minimax">MiniMax</option>
              <option value="siliconflow">SiliconFlow</option>
              <option value="zhipu">智谱</option>
              <option value="moonshot">Moonshot</option>
            </select>
            <button
              v-if="slotList.length > 1"
              class="btn-remove-key"
              aria-label="移除"
              @click="removeSlot(index)"
            >
              ×
            </button>
          </div>
          <div class="slot-fields">
            <input
              v-model="slot.api_key"
              :type="showMultiKeys ? 'text' : 'password'"
              class="input-gothic"
              placeholder="API Key"
            />
            <input
              v-model="slot.model"
              class="input-gothic slot-model-input"
              placeholder="模型名 (如 deepseek-chat)"
            />
            <input
              v-model="slot.base_url"
              class="input-gothic slot-url-input"
              placeholder="Base URL (如 https://api.deepseek.com/v1)"
            />
            <div class="rate-limit-mini">
              <input
                v-model.number="slot.rate_limit"
                type="number"
                min="1"
                max="100"
                class="input-gothic rate-input"
              />
              <span class="rate-unit">次/分</span>
            </div>
          </div>
        </div>
      </div>

      <div class="multi-key-actions">
        <button class="btn-gothic btn-add-key" @click="addSlot">
          ➕ 添加Key
        </button>

        <button
          class="btn-gothic btn-save-multi"
          :disabled="validSlotCount === 0"
          @click="saveCrossProviderConfig"
        >
          💾 保存配置
        </button>
      </div>

      <div
        v-if="parallelInfo.enabled && parallelInfo.cost_report"
        class="parallel-stats"
      >
        <h4 style="color: var(--gold-accent); margin-bottom: 10px">
          📊 实时统计
        </h4>
        <div class="stats-grid">
          <div class="stat-item">
            <span class="stat-label">写作调用</span>
            <span class="stat-value">{{
              parallelInfo.cost_report.writing_calls || 0
            }}</span>
          </div>
          <div class="stat-item">
            <span class="stat-label">监控调用</span>
            <span class="stat-value">{{
              parallelInfo.cost_report.monitoring_calls || 0
            }}</span>
          </div>
          <div class="stat-item">
            <span class="stat-label">总调用</span>
            <span class="stat-value">{{
              parallelInfo.cost_report.total_calls || 0
            }}</span>
          </div>
          <div class="stat-item">
            <span class="stat-label">写作模型</span>
            <span class="stat-value small">{{
              parallelInfo.cost_report.writing_model || "-"
            }}</span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from "vue";
import { useApiConfigStore } from "../stores/apiConfig";
import axios from "../utils/axios";

import { showToast } from "../utils/toast";
const apiConfigStore = useApiConfigStore();

const providers = computed(() => apiConfigStore.providers);
const loadingProviders = computed(() => apiConfigStore.loading);

const config = ref({
  base_url: "",
  api_key: "",
  model: "",
});

const showKey = ref(false);
const showMultiKeys = ref(false);
const testing = ref(false);
const detectedProvider = ref("unknown");
const testResult = ref({
  success: false,
  message: "",
  provider: null,
  available_models: [],
});

const slotList = ref([createEmptySlot()]);
const parallelInfo = ref({
  enabled: false,
  writing_keys: 0,
  writing_throughput: 0,
  cost_report: null,
});

const totalThroughput = computed(() =>
  slotList.value.reduce((sum, s) => sum + (s.rate_limit || 10), 0),
);
const validSlotCount = computed(
  () => slotList.value.filter((s) => s.api_key && s.api_key.trim()).length,
);

function createEmptySlot() {
  return { api_key: "", model: "", base_url: "", provider: "", rate_limit: 10 };
}

const PROVIDER_PRESETS = {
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

onMounted(() => {
  apiConfigStore.fetchProviders();
  loadCurrentConfig();
  loadParallelInfo();
});

async function loadCurrentConfig() {
  try {
    const res = await axios.get("/config/");
    if (res.data.success) {
      const data = res.data.data;
      config.value.base_url = data.base_url || "";
      config.value.model = data.model || "";
      config.value.api_key = "";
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
      parallelInfo.value = res.data.data;
    }
  } catch (e) {
    console.error("加载并行信息失败:", e);
    showToast("加载并行信息失败", "warning");
  }
}

function autoDetectProvider() {
  if (!config.value.base_url) {
    detectedProvider.value = "unknown";
    return;
  }

  // 简单的URL匹配
  const url = config.value.base_url.toLowerCase();

  if (url.includes("openai.com")) {
    detectedProvider.value = "openai";
  } else if (url.includes("anthropic.com")) {
    detectedProvider.value = "anthropic";
  } else if (url.includes("deepseek.com")) {
    detectedProvider.value = "deepseek";
  } else if (url.includes("minimax.chat") || url.includes("minimaxi.com")) {
    detectedProvider.value = "minimax";
  } else if (url.includes("aliyuncs.com") || url.includes("dashscope")) {
    detectedProvider.value = "dashscope";
  } else if (url.includes("siliconflow.cn")) {
    detectedProvider.value = "siliconflow";
  } else if (url.includes("bigmodel.cn")) {
    detectedProvider.value = "zhipu";
  } else if (url.includes("moonshot.cn")) {
    detectedProvider.value = "moonshot";
  } else {
    detectedProvider.value = "custom";
  }
}

async function testConnection() {
  if (!config.value.base_url || !config.value.api_key) {
    showToast("请填写API URL和API Key", "warning");
    return;
  }

  testing.value = true;
  testResult.value = {
    success: false,
    message: "",
    provider: null,
    available_models: [],
  };

  try {
    const result = await apiConfigStore.testConnection({
      api_key: config.value.api_key,
      base_url: config.value.base_url,
      model: config.value.model || undefined,
    });

    testResult.value = result;

    if (result.success) {
      showToast("连接测试成功！", "success");
    } else {
      showToast(result.message, "error");
    }
  } catch (error) {
    console.error("测试失败:", error);
    testResult.value = {
      success: false,
      message: "❌ 测试请求失败，请检查网络",
      provider: null,
      available_models: [],
    };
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
    await apiConfigStore.saveConfig({
      api_key: config.value.api_key,
      base_url: config.value.base_url,
      model: config.value.model,
      provider: testResult.value.provider,
    });

    showToast("配置已保存并即时生效！", "success");
  } catch (error) {
    console.error("保存失败:", error);
    showToast("保存失败", "error");
  }
}

function selectModel(model) {
  config.value.model = model;
}

function quickFill(provider) {
  config.value.base_url = provider.url;
  config.value.model = "";
  autoDetectProvider();
  showToast(`已填充 ${provider.name} 的配置`, "info");
}

function getProviderName(id) {
  const names = {
    openai: "OpenAI",
    anthropic: "Anthropic Claude",
    deepseek: "DeepSeek",
    minimax: "MiniMax",
    dashscope: "阿里云通义千问",
    siliconflow: "SiliconFlow",
    zhipu: "智谱AI",
    moonshot: "月之暗面",
    custom: "自定义",
    unknown: "未识别",
  };
  return names[id] || id;
}

function getProviderIcon(id) {
  const icons = {
    openai: "🟢",
    anthropic: "🔴",
    deepseek: "🔵",
    minimax: "🟡",
    dashscope: "🟠",
    siliconflow: "⚪",
    zhipu: "🟣",
    moonshot: "🌙",
    custom: "⚙️",
  };
  return icons[id] || "❓";
}

function addSlot() {
  slotList.value.push(createEmptySlot());
}

function removeSlot(index) {
  slotList.value.splice(index, 1);
}

function onProviderChange(index) {
  const slot = slotList.value[index];
  const preset = PROVIDER_PRESETS[slot.provider];
  if (preset) {
    slot.model = preset.model;
    slot.base_url = preset.base_url;
  }
}

async function saveCrossProviderConfig() {
  const validSlots = slotList.value.filter(
    (s) => s.api_key && s.api_key.trim(),
  );
  if (validSlots.length === 0) {
    showToast("请至少填写一个API Key", "warning");
    return;
  }

  try {
    const res = await axios.post("/config/cross-provider", {
      slots: validSlots.map((s) => ({
        api_key: s.api_key.trim(),
        model: s.model || null,
        base_url: s.base_url || null,
        provider: s.provider || null,
        rate_limit: s.rate_limit || 10,
      })),
      default_rate_limit: 10,
    });
    if (res.data.success) {
      const saveData = res.data.data || res.data;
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
</script>

<style scoped>
.custom-api-page {
  animation: fadeIn 0.6s ease-in;
}

.api-config-container {
  display: grid;
  grid-template-columns: 1fr 400px;
  gap: 20px;
  margin-top: 20px;
}

.config-form {
  min-height: 500px;
}

.form-group {
  margin-bottom: 20px;
}

.form-group label {
  display: block;
  color: var(--ink-light);
  margin-bottom: 8px;
  font-size: 14px;
  letter-spacing: 1px;
}

.hint {
  color: var(--ink-medium);
  font-size: 12px;
  margin-top: 5px;
}

.input-with-toggle {
  position: relative;
  display: flex;
  align-items: center;
}

.input-with-toggle input {
  flex: 1;
  padding-right: 40px;
}

.toggle-btn {
  position: absolute;
  right: 10px;
  background: none;
  border: none;
  cursor: pointer;
  font-size: 16px;
  padding: 5px;
}

.provider-badge {
  display: inline-block;
  padding: 8px 16px;
  border-radius: 20px;
  font-size: 14px;
  font-weight: bold;
  background: var(--bg-tertiary);
  border: 2px solid var(--border-gold);
  color: var(--ink-light);
}

.form-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.help-link {
  color: var(--gold-accent);
  text-decoration: none;
  font-size: 13px;
  padding: 6px 12px;
  border: 1px solid var(--border-gold);
  border-radius: 4px;
  transition: all 0.3s;
}

.help-link:hover {
  background: rgba(212, 168, 67, 0.08);
  border-color: var(--gold-accent);
}

.provider-badge.openai {
  border-color: #10a37f;
  color: #10a37f;
}
.provider-badge.anthropic {
  border-color: #d97757;
  color: #d97757;
}
.provider-badge.deepseek {
  border-color: #4facfe;
  color: #4facfe;
}
.provider-badge.minimax {
  border-color: #ffd700;
  color: #ffd700;
}
.provider-badge.dashscope {
  border-color: #ff6b35;
  color: #ff6b35;
}
.provider-badge.siliconflow {
  border-color: #c0c0c0;
  color: #c0c0c0;
}
.provider-badge.zhipu {
  border-color: #9333ea;
  color: #9333ea;
}
.provider-badge.moonshot {
  border-color: #f59e0b;
  color: #f59e0b;
}
.provider-badge.custom {
  border-color: var(--cinnabar);
  color: var(--cinnabar);
}

.model-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 10px;
}

.model-tag {
  padding: 6px 12px;
  background: rgba(194, 58, 43, 0.15);
  border: 1px solid var(--border-gold);
  border-radius: 12px;
  font-size: 12px;
  color: var(--ink-light);
  cursor: pointer;
  transition: all 0.3s;
}

.model-tag:hover {
  background: var(--cinnabar-dark);
  color: var(--paper-light);
  border-color: var(--cinnabar);
}

.form-actions {
  display: flex;
  gap: 10px;
  margin-top: 30px;
}

.test-result {
  margin-top: 20px;
  padding: 15px;
  border-radius: 6px;
  border-left: 4px solid;
}

.test-result.success {
  background: rgba(45, 80, 22, 0.2);
  border-color: var(--jade-green);
  color: var(--jade-light);
}

.test-result.error {
  background: rgba(194, 58, 43, 0.15);
  border-color: var(--cinnabar);
  color: var(--cinnabar);
}

.providers-list {
  height: fit-content;
}

.loading-small {
  display: flex;
  justify-content: center;
  padding: 20px;
}

.provider-grid {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.provider-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  background: var(--bg-tertiary);
  border: 1px solid var(--border-ink);
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.3s;
}

.provider-item:hover {
  background: var(--bg-secondary);
  border-color: var(--border-gold);
  transform: translateX(5px);
}

.provider-icon {
  font-size: 24px;
}

.provider-info h4 {
  color: var(--paper-white);
  font-size: 14px;
  margin-bottom: 4px;
}

.provider-url {
  color: var(--ink-medium);
  font-size: 11px;
  word-break: break-all;
}

.cinnabar-text {
  color: var(--cinnabar);
  letter-spacing: 1px;
}

@media (max-width: 1200px) {
  .api-config-container {
    grid-template-columns: 1fr;
  }
}

.multi-key-section {
  padding: 24px;
}

.parallel-badge {
  padding: 6px 14px;
  border-radius: 16px;
  font-size: 13px;
  background: rgba(45, 80, 22, 0.2);
  border: 1px solid var(--jade-green);
  color: var(--jade-light);
}

.parallel-badge.disabled {
  background: rgba(100, 100, 100, 0.15);
  border-color: var(--ink-medium);
  color: var(--ink-light);
}

.speed-comparison {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin-bottom: 20px;
  padding: 16px;
  background: rgba(0, 0, 0, 0.2);
  border-radius: 8px;
}

.speed-bar {
  display: flex;
  align-items: center;
  gap: 12px;
}

.speed-label {
  width: 60px;
  font-size: 13px;
  color: var(--ink-light);
  text-align: right;
}

.speed-track {
  flex: 1;
  height: 20px;
  background: rgba(0, 0, 0, 0.3);
  border-radius: 10px;
  overflow: hidden;
}

.speed-fill {
  height: 100%;
  border-radius: 10px;
  transition: width 0.5s ease;
}

.speed-fill.single {
  background: linear-gradient(90deg, var(--ink-medium), var(--ink-light));
}

.speed-fill.multi {
  background: linear-gradient(90deg, var(--jade-green), var(--jade-light));
}

.speed-value {
  width: 80px;
  font-size: 13px;
  color: var(--ink-light);
}

.speed-value.highlight {
  color: var(--jade-light);
  font-weight: 700;
}

.key-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin-bottom: 16px;
}

.slot-list {
  display: flex;
  flex-direction: column;
  gap: 14px;
  margin-bottom: 16px;
}

.slot-item {
  padding: 14px;
  background: rgba(0, 0, 0, 0.2);
  border: 1px solid var(--border-ink);
  border-radius: 8px;
}

.slot-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 10px;
}

.slot-index {
  font-size: 14px;
  color: var(--gold-accent);
  font-weight: 600;
  min-width: 50px;
}

.provider-select {
  flex: 1;
  max-width: 180px;
  padding: 6px 10px;
  font-size: 13px;
}

.slot-fields {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
}

.slot-fields .input-gothic {
  font-size: 13px;
  padding: 8px 10px;
}

.slot-model-input {
  grid-column: 1;
}

.slot-url-input {
  grid-column: 2;
}

.rate-limit-mini {
  display: flex;
  align-items: center;
  gap: 6px;
  grid-column: 1;
}

.rate-limit-mini .rate-input {
  width: 60px;
}

@media (max-width: 768px) {
  .slot-fields {
    grid-template-columns: 1fr;
  }
}

.key-item {
  display: flex;
  align-items: center;
  gap: 10px;
}

.key-index {
  width: 60px;
  font-size: 13px;
  color: var(--gold-accent);
  font-weight: 600;
}

.key-input {
  flex: 1;
}

.btn-remove-key {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: rgba(194, 58, 43, 0.15);
  border: 1px solid var(--cinnabar-dark);
  color: var(--cinnabar);
  font-size: 18px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s;
}

.btn-remove-key:hover {
  background: var(--cinnabar-dark);
  color: var(--paper-light);
}

.multi-key-actions {
  display: flex;
  align-items: flex-end;
  gap: 16px;
  flex-wrap: wrap;
}

.btn-add-key {
  background: rgba(212, 168, 67, 0.1);
  border-color: var(--gold-accent);
  color: var(--gold-light);
}

.btn-add-key:hover {
  background: rgba(212, 168, 67, 0.2);
}

.rate-limit-control {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.rate-limit-control label {
  font-size: 12px;
  color: var(--ink-light);
}

.rate-input-group {
  display: flex;
  align-items: center;
  gap: 8px;
}

.rate-input {
  width: 80px;
  text-align: center;
}

.rate-unit {
  font-size: 13px;
  color: var(--ink-light);
}

.btn-save-multi {
  background: var(--jade-green);
  border-color: var(--jade-light);
  color: white;
}

.btn-save-multi:hover:not(:disabled) {
  background: var(--jade-light);
  box-shadow: 0 4px 12px rgba(45, 80, 22, 0.3);
}

.parallel-stats {
  margin-top: 20px;
  padding-top: 16px;
  border-top: 1px solid var(--border-ink);
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
}

.stat-item {
  text-align: center;
  padding: 10px;
  background: rgba(0, 0, 0, 0.2);
  border-radius: 6px;
}

.stat-label {
  display: block;
  font-size: 11px;
  color: var(--ink-light);
  margin-bottom: 4px;
}

.stat-value {
  display: block;
  font-size: 18px;
  font-weight: 700;
  color: var(--gold-accent);
}

.stat-value.small {
  font-size: 12px;
  font-weight: 400;
  color: var(--ink-light);
  word-break: break-all;
}
</style>
