<template>
  <div class="provider-badge" :class="providerId">
    {{ providerName }}
  </div>
</template>

<script setup>
import { computed } from "vue";

const props = defineProps({
  providerId: {
    type: String,
    required: true,
  },
});

const providerName = computed(() => {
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
  return names[props.providerId] || props.providerId;
});
</script>

<style scoped>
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
</style>
