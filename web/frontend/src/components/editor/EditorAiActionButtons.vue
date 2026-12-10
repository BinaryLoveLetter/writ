<template>
  <div class="ai-actions">
    <button
      class="btn-gothic btn-small"
      data-testid="ai-generate-chapter"
      :disabled="aiLoading"
      aria-label="生成章节"
      @click="$emit('generate-chapter')"
    >
      ✨ 生成章节
    </button>
    <button
      class="btn-gothic btn-small"
      :disabled="aiLoading"
      aria-label="流式续写"
      @click="$emit('continue-stream')"
    >
      🔥 流式续写
    </button>
    <button
      class="btn-gothic btn-small"
      :disabled="aiLoading"
      aria-label="续写建议"
      @click="$emit('suggest-continuation')"
    >
      💡 续写建议
    </button>
    <button
      class="btn-gothic btn-small"
      aria-label="一致性检查"
      @click="$emit('check-consistency')"
    >
      🔍 一致性检查
    </button>
    <button
      class="btn-gothic btn-small"
      :disabled="aiLoading"
      aria-label="生成总结"
      @click="$emit('summarize-text')"
    >
      📝 生成总结
    </button>
    <button
      class="btn-gothic btn-small"
      :disabled="aiLoading"
      aria-label="细节扩写"
      @click="$emit('expand-selection', 'detail')"
    >
      🎨 细节扩写
    </button>
    <button
      class="btn-gothic btn-small"
      :disabled="aiLoading"
      aria-label="情感扩写"
      @click="$emit('expand-selection', 'emotion')"
    >
      💕 情感扩写
    </button>
    <button
      class="btn-gothic btn-small"
      :disabled="aiLoading"
      aria-label="动作扩写"
      @click="$emit('expand-selection', 'action')"
    >
      ⚔️ 动作扩写
    </button>
    <button
      class="btn-gothic btn-small"
      data-testid="ai-self-check-chapter"
      :disabled="aiLoading"
      aria-label="章节自检"
      @click="$emit('self-check-chapter')"
    >
      🩺 章节自检
    </button>
    <button
      class="btn-gothic btn-small"
      :disabled="aiLoading"
      aria-label="AI痕迹检测"
      @click="$emit('anti-slop-check')"
    >
      🧹 AI痕迹检测
    </button>
    <button
      class="btn-gothic btn-small"
      :disabled="aiLoading"
      aria-label="AI检测评分"
      @click="$emit('ai-detect-chapter')"
    >
      🎯 AI检测评分
    </button>
    <button
      class="btn-gothic btn-small"
      :disabled="aiLoading"
      aria-label="规则审查"
      @click="$emit('rule-audit-check')"
    >
      📏 规则审查
    </button>
    <button
      class="btn-gothic btn-small"
      aria-label="语音旁白"
      @click="$emit('toggle-speech')"
    >
      {{ isSpeaking ? "⏹️ 停止朗读" : "🔊 语音旁白" }}
    </button>
    <button
      class="btn-gothic btn-small"
      :disabled="aiLoading"
      aria-label="氛围配图"
      @click="$emit('generate-mood-image')"
    >
      🖼️ 氛围配图
    </button>

    <div class="quick-pipeline">
      <h4>🚀 一键创作流程</h4>
      <div class="pipeline-steps">
        <button
          class="btn-gothic btn-small pipeline-step"
          aria-label="Step1"
          @click="$emit('generate-checklist')"
        >
          1️⃣ 生成Checklist
        </button>
        <span class="pipeline-arrow">→</span>
        <button
          class="btn-gothic btn-small pipeline-step"
          :disabled="aiLoading"
          aria-label="Step2"
          @click="$emit('generate-chapter')"
        >
          2️⃣ 生成章节
        </button>
        <span class="pipeline-arrow">→</span>
        <button
          class="btn-gothic btn-small pipeline-step"
          aria-label="Step3"
          @click="$emit('check-consistency')"
        >
          3️⃣ 质量检查
        </button>
        <span class="pipeline-arrow">→</span>
        <button
          class="btn-gothic btn-small pipeline-step"
          aria-label="Step4"
          @click="$emit('check-checklist')"
        >
          4️⃣ 验收Checklist
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
defineProps({
  aiLoading: { type: Boolean, default: false },
  isSpeaking: { type: Boolean, default: false },
});

defineEmits([
  "generate-chapter",
  "continue-stream",
  "suggest-continuation",
  "check-consistency",
  "summarize-text",
  "expand-selection",
  "self-check-chapter",
  "anti-slop-check",
  "ai-detect-chapter",
  "rule-audit-check",
  "toggle-speech",
  "generate-mood-image",
  "generate-checklist",
  "check-checklist",
]);
</script>

<style scoped>
.ai-actions {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.quick-pipeline {
  margin-top: 12px;
  padding-top: 10px;
  border-top: 1px solid var(--border-color, #333);
}

.quick-pipeline h4 {
  font-size: 13px;
  margin-bottom: 6px;
  color: #d4a017;
}

.pipeline-steps {
  display: flex;
  align-items: center;
  gap: 4px;
  flex-wrap: wrap;
}

.pipeline-arrow {
  color: var(--text-secondary, #aaa);
  font-size: 14px;
}

.pipeline-step {
  font-size: 11px;
  padding: 4px 8px;
}
</style>
