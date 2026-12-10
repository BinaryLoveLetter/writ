<template>
  <div class="form-group">
    <label>生成模式</label>
    <div class="mode-options">
      <label class="mode-option" :class="{ active: sequentialGeneration }">
        <input
          type="radio"
          :checked="sequentialGeneration"
          @change="$emit('update-sequential-generation', true)"
        />
        <span>🔗 顺序生成</span>
        <small>逐章生成，情节连贯性最佳（推荐长篇）</small>
      </label>
      <label class="mode-option" :class="{ active: !sequentialGeneration }">
        <input
          type="radio"
          :checked="!sequentialGeneration"
          @change="$emit('update-sequential-generation', false)"
        />
        <span>⚡ 并发生成</span>
        <small>多章同时生成，速度快但连贯性稍弱</small>
      </label>
    </div>
    <div class="param-explain">
      <p>
        💡
        <b>模式区别：</b
        >顺序生成是写完第1章再写第2章，AI知道前文内容，情节自然连贯；并发生成是同时写多章，速度快但各章之间可能缺乏呼应。20万字以下两种差别不大，50万字以上强烈推荐顺序生成。
      </p>
    </div>
  </div>

  <div v-if="!sequentialGeneration" class="form-group">
    <label>并发数</label>
    <input
      type="number"
      :value="maxConcurrent"
      min="1"
      max="10"
      placeholder="例如：3"
      class="input-gothic"
      @input="$emit('update-max-concurrent', Number($event.target.value))"
    />
    <small>同时生成的章节数，越高越快但可能触发API限流</small>
    <div class="param-explain">
      <p>
        💡
        <b>并发数：</b
        >即同时让AI写几章。建议设为2-3，太高容易触发API频率限制导致生成失败。
      </p>
    </div>
  </div>
</template>

<script setup>
defineProps({
  sequentialGeneration: { type: Boolean, required: true },
  maxConcurrent: { type: Number, required: true },
});

defineEmits(["update-max-concurrent", "update-sequential-generation"]);
</script>

<style scoped>
.form-group {
  margin-bottom: 20px;
}

.form-group label {
  display: block;
  color: var(--paper-white);
  margin-bottom: 8px;
  font-weight: 600;
  font-size: 14px;
  letter-spacing: 1px;
}

.form-group input[type="number"] {
  width: 100%;
  padding: 10px 14px;
  background: var(--bg-dark);
  border: 1px solid var(--border-gold);
  border-radius: 4px;
  color: var(--paper-white);
  font-size: 14px;
  font-family: var(--font-primary);
}

.form-group input[type="number"]:focus {
  outline: none;
  border-color: var(--gold-accent);
  box-shadow: 0 0 8px rgba(212, 168, 67, 0.15);
}

.form-group small {
  display: block;
  color: var(--ink-light);
  margin-top: 4px;
  font-size: 12px;
}

.param-explain {
  margin-top: 10px;
  padding: 12px 14px;
  background: rgba(212, 168, 67, 0.05);
  border-left: 3px solid var(--gold-accent);
  border-radius: 0 6px 6px 0;
}

.param-explain p {
  margin: 6px 0;
  color: var(--paper-white);
  font-size: 13px;
  line-height: 1.7;
}

.param-explain b {
  color: var(--gold-light);
}

.mode-options {
  display: flex;
  gap: 12px;
}

.mode-option {
  flex: 1;
  display: flex;
  flex-direction: column;
  padding: 14px;
  background: var(--bg-dark);
  border: 2px solid var(--border-gold);
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.3s;
}

.mode-option:hover {
  border-color: var(--gold-accent);
}

.mode-option.active {
  border-color: var(--cinnabar);
  background: rgba(194, 58, 43, 0.08);
}

.mode-option input[type="radio"] {
  margin-bottom: 4px;
  accent-color: var(--cinnabar);
}

.mode-option span {
  color: var(--paper-white);
  font-weight: 600;
  font-size: 14px;
}

.mode-option small {
  margin-top: 4px;
  color: var(--ink-light);
}

@media (max-width: 768px) {
  .mode-options {
    flex-direction: column;
  }
}
</style>
