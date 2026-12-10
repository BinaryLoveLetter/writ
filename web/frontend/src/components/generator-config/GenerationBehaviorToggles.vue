<template>
  <div class="form-group checkbox-group">
    <label>
      <input
        type="checkbox"
        :checked="enableQualityCheck"
        @change="$emit('update-enable-quality-check', $event.target.checked)"
      />
      启用质量检查（推荐）
    </label>
    <div class="param-explain inline">
      <p>每章生成后自动检查人物一致性、情节逻辑等，发现问题会自动重试</p>
    </div>
    <label>
      <input
        type="checkbox"
        :checked="autoRetry"
        @change="$emit('update-auto-retry', $event.target.checked)"
      />
      自动重试失败章节
    </label>
    <div class="param-explain inline">
      <p>生成失败时自动重试最多2次，避免因偶发错误导致整本书中断</p>
    </div>
    <label>
      <input
        type="checkbox"
        :checked="strictPublishGate"
        @change="$emit('update-strict-publish-gate', $event.target.checked)"
      />
      启用起点发布严格闸门
    </label>
    <div class="param-explain inline">
      <p>
        起点发布风险为 BLOCKED
        时，自动重试后仍不通过则不保存该章，并计入失败章节。
      </p>
    </div>
    <label>
      <input
        type="checkbox"
        :checked="longSerialMode"
        @change="$emit('update-long-serial-mode', $event.target.checked)"
      />
      启用千万字长篇生产模式
    </label>
    <div class="param-explain inline">
      <p>
        开启后按顺序生成，允许最高 5000
        章，并注入结构化上下文包控制主线、人物、伏笔和重复桥段。
      </p>
    </div>
    <label>
      <input
        type="checkbox"
        :checked="enableVolumeSummary"
        @change="$emit('update-enable-volume-summary', $event.target.checked)"
      />
      启用卷级摘要（长篇推荐）
    </label>
    <div class="param-explain inline">
      <p>
        每卷结束后自动生成摘要，下一卷生成时参考，保持跨卷情节连贯。50万字以上强烈建议开启
      </p>
    </div>
  </div>
</template>

<script setup>
defineProps({
  autoRetry: { type: Boolean, default: false },
  enableQualityCheck: { type: Boolean, default: false },
  strictPublishGate: { type: Boolean, default: false },
  longSerialMode: { type: Boolean, default: false },
  enableVolumeSummary: { type: Boolean, default: false },
});

defineEmits([
  "update-auto-retry",
  "update-enable-quality-check",
  "update-strict-publish-gate",
  "update-long-serial-mode",
  "update-enable-volume-summary",
]);
</script>

<style scoped>
.form-group {
  margin-bottom: 20px;
}

.checkbox-group {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.checkbox-group label {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  font-weight: 400;
  font-size: 13px;
  color: var(--paper-white);
  margin-bottom: 8px;
  letter-spacing: 1px;
}

.checkbox-group input[type="checkbox"] {
  accent-color: var(--cinnabar);
}

.param-explain {
  margin-top: 10px;
  padding: 12px 14px;
  background: rgba(212, 168, 67, 0.05);
  border-left: 3px solid var(--gold-accent);
  border-radius: 0 6px 6px 0;
}

.param-explain.inline {
  margin-top: 4px;
  margin-left: 24px;
  padding: 6px 10px;
  background: rgba(212, 168, 67, 0.03);
  border-left-width: 2px;
}

.param-explain p {
  margin: 6px 0;
  color: var(--paper-white);
  font-size: 13px;
  line-height: 1.7;
}

.param-explain.inline p {
  font-size: 12px;
  margin: 3px 0;
  color: var(--ink-light);
}
</style>
