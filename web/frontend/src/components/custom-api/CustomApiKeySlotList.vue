<template>
  <div class="slot-list">
    <div v-for="(slot, index) in slotList" :key="index" class="slot-item">
      <div class="slot-header">
        <span class="slot-index">🔑 #{{ index + 1 }}</span>
        <select
          v-model="slot.provider"
          class="input-gothic provider-select"
          @change="$emit('provider-change', index)"
        >
          <option value="">自定义</option>
          <option
            v-for="provider in providerOptions"
            :key="provider.value"
            :value="provider.value"
          >
            {{ provider.label }}
          </option>
        </select>
        <button
          v-if="slotList.length > 1"
          class="btn-remove-key"
          aria-label="移除"
          @click="$emit('remove-slot', index)"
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
</template>

<script setup>
const providerOptions = [
  { value: "deepseek", label: "DeepSeek" },
  { value: "openai", label: "OpenAI" },
  { value: "qwen", label: "通义千问" },
  { value: "anthropic", label: "Anthropic" },
  { value: "minimax", label: "MiniMax" },
  { value: "siliconflow", label: "SiliconFlow" },
  { value: "zhipu", label: "智谱" },
  { value: "moonshot", label: "Moonshot" },
];

defineProps({
  showMultiKeys: {
    type: Boolean,
    default: false,
  },
  slotList: {
    type: Array,
    required: true,
  },
});

defineEmits(["remove-slot", "provider-change"]);
</script>

<style scoped>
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

.rate-input {
  width: 80px;
  text-align: center;
}

.rate-unit {
  font-size: 13px;
  color: var(--ink-light);
}

@media (max-width: 768px) {
  .slot-fields {
    grid-template-columns: 1fr;
  }
}
</style>
