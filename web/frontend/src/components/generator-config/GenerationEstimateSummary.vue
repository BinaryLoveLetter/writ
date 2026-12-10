<template>
  <div>
    <div class="estimated-info">
      <p>📊 规模：{{ currentScaleLabel }}</p>
      <p>📝 预估总字数：{{ estimatedWords }}万字</p>
      <p>📚 卷数：{{ volumeCount }}卷</p>
      <p>⏱️ 预计耗时：{{ estimatedTime }}</p>
      <p>💰 预估成本：¥{{ estimatedCost }}</p>
      <p>
        🔄 生成模式：{{
          config.sequential_generation ? "顺序（推荐）" : "并发"
        }}
      </p>
    </div>

    <div class="warning-box">
      <p>⚠️ 重要提示：</p>
      <ul>
        <li>
          <b>首次使用请从「20万短故事」开始</b>，确认效果满意后再尝试更大规模
        </li>
        <li>百万字长篇生成可能需要数小时，请保持页面打开</li>
        <li>支持断点续传，意外中断后可继续</li>
        <li>AI生成的内容可能需要人工润色修改，不建议直接发布</li>
        <li>创意度越高，结果越不可预测——如果效果不理想，请降低创意度重试</li>
        <li>生成前请确保已在「机关术」中配置好可用的API密钥</li>
      </ul>
    </div>
  </div>
</template>

<script setup>
defineProps({
  config: { type: Object, required: true },
  volumeCount: { type: Number, default: 0 },
  estimatedWords: { type: String, default: "0" },
  currentScaleLabel: { type: String, default: "" },
  estimatedTime: { type: String, default: "" },
  estimatedCost: { type: String, default: "0" },
});
</script>

<style scoped>
.estimated-info {
  background: var(--bg-dark);
  padding: 18px;
  border-radius: 6px;
  margin: 20px 0;
  border-left: 3px solid var(--gold-accent);
}

.estimated-info p {
  margin: 8px 0;
  color: var(--paper-white);
  font-size: 14px;
  line-height: 1.6;
}

.warning-box {
  background: rgba(255, 193, 7, 0.08);
  border: 1px solid rgba(255, 193, 7, 0.3);
  border-radius: 6px;
  padding: 16px;
  margin: 20px 0;
}

.warning-box p {
  color: #ffc107;
  margin: 0 0 8px 0;
  font-weight: bold;
  font-size: 14px;
}

.warning-box ul {
  margin: 0;
  padding-left: 20px;
  color: var(--ink-light);
}

.warning-box li {
  margin: 6px 0;
  font-size: 13px;
  line-height: 1.5;
}
</style>
