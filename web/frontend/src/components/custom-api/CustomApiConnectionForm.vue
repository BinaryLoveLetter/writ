<template>
  <div class="config-form gothic-card">
    <div class="form-header">
      <h3 class="cinnabar-text">🔧 API连接配置</h3>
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
        :value="config.base_url"
        class="input-gothic"
        placeholder="例如: https://api.minimax.chat/v1"
        @input="updateConfig('base_url', $event.target.value)"
      />
      <p class="hint">支持OpenAI兼容的API端点</p>
    </div>

    <div class="form-group">
      <label>API Key *</label>
      <div class="input-with-toggle">
        <input
          :value="config.api_key"
          :type="showKey ? 'text' : 'password'"
          class="input-gothic"
          placeholder="输入您的API密钥"
          @input="updateConfig('api_key', $event.target.value)"
        />
        <button
          class="toggle-btn"
          :aria-label="showKey ? '隐藏密码' : '显示密码'"
          @click="$emit('toggle-key')"
        >
          {{ showKey ? "🙈" : "👁️" }}
        </button>
      </div>
    </div>

    <div class="form-group">
      <label>识别的提供商</label>
      <CustomApiProviderBadge :provider-id="detectedProvider" />
    </div>

    <CustomApiModelPicker
      :available-models="testResult.available_models"
      :has-provider="Boolean(testResult.provider)"
      :model="config.model"
      @select-model="$emit('select-model', $event)"
      @update-model="updateConfig('model', $event)"
    />

    <div class="form-actions">
      <button class="btn-gothic" :disabled="testing" @click="$emit('test')">
        {{ testing ? "🔄 测试中..." : "🧪 测试连接" }}
      </button>

      <button class="btn-gothic save-btn" @click="$emit('save')">
        💾 保存配置
      </button>
    </div>

    <CustomApiTestResult :test-result="testResult" />
  </div>
</template>

<script setup>
import CustomApiModelPicker from "./CustomApiModelPicker.vue";
import CustomApiProviderBadge from "./CustomApiProviderBadge.vue";
import CustomApiTestResult from "./CustomApiTestResult.vue";

defineProps({
  config: {
    type: Object,
    required: true,
  },
  detectedProvider: {
    type: String,
    required: true,
  },
  showKey: {
    type: Boolean,
    default: false,
  },
  testing: {
    type: Boolean,
    default: false,
  },
  testResult: {
    type: Object,
    required: true,
  },
});

const emit = defineEmits([
  "detect-provider",
  "save",
  "select-model",
  "test",
  "toggle-key",
  "update-config",
]);

function updateConfig(field, value) {
  emit("update-config", { field, value });
  if (field === "base_url") {
    emit("detect-provider");
  }
}
</script>

<style scoped>
.config-form {
  min-height: 500px;
}

.form-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.form-header h3 {
  margin: 0;
}

.cinnabar-text {
  color: var(--cinnabar);
  letter-spacing: 1px;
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

.form-actions {
  display: flex;
  gap: 10px;
  margin-top: 30px;
}

.save-btn {
  background: var(--jade-green);
  border-color: var(--jade-light);
}
</style>
