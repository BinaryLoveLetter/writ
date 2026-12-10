<template>
  <div class="form-group">
    <label>🎨 创意度 (0-1)　当前：{{ creativity }}</label>
    <input
      type="range"
      :value="creativity"
      min="0"
      max="1"
      step="0.1"
      @input="$emit('update-creativity', Number($event.target.value))"
    />
    <div class="creativity-scale">
      <span class="cs-low" :class="{ active: creativity <= 0.3 }">
        保守 0-0.3
      </span>
      <span
        class="cs-mid"
        :class="{ active: creativity > 0.3 && creativity <= 0.6 }"
      >
        平衡 0.4-0.6
      </span>
      <span
        class="cs-rec"
        :class="{ active: creativity > 0.6 && creativity <= 0.8 }"
      >
        推荐 0.7-0.8
      </span>
      <span class="cs-high" :class="{ active: creativity > 0.8 }">
        奔放 0.9-1.0
      </span>
    </div>
    <div class="param-explain">
      <p>💡 <b>创意度 = AI的"想象力开关"</b></p>
      <ul>
        <li>
          <b>0~0.3 保守：</b
          >AI严格按大纲写，文字稳定但可能平淡，适合需要精确控制的场景
        </li>
        <li><b>0.4~0.6 平衡：</b>适度发挥，基本遵循大纲，偶尔有小惊喜</li>
        <li>
          <b>0.7~0.8 推荐：</b>最佳平衡点！既有创意又不失控，适合大多数网文 ←
          <b>新手首选</b>
        </li>
        <li>
          <b>0.9~1.0 奔放：</b
          >AI大幅发挥，可能出现意想不到的情节转折，但也可能偏离大纲、前后矛盾
        </li>
      </ul>
      <p>
        ⚠️
        创意度越高，生成结果越不可预测。如果发现情节跑偏，请降低创意度重新生成。
      </p>
    </div>
  </div>
</template>

<script setup>
defineProps({
  creativity: { type: Number, required: true },
});

defineEmits(["update-creativity"]);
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

.form-group input[type="range"] {
  width: 100%;
  accent-color: var(--cinnabar);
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

.param-explain ul {
  margin: 6px 0;
  padding-left: 18px;
}

.param-explain li {
  margin: 5px 0;
  color: var(--paper-white);
  font-size: 13px;
  line-height: 1.6;
}

.param-explain b {
  color: var(--gold-light);
}

.creativity-scale {
  display: flex;
  gap: 0;
  margin-top: 8px;
  border: 1px solid var(--border-gold);
  border-radius: 4px;
  overflow: hidden;
}

.creativity-scale span {
  flex: 1;
  text-align: center;
  padding: 6px 4px;
  font-size: 11px;
  color: var(--ink-light);
  background: var(--bg-dark);
  transition: all 0.3s;
  letter-spacing: 0.5px;
}

.creativity-scale span.active {
  font-weight: 700;
  color: white;
}

.cs-low.active {
  background: rgba(58, 122, 82, 0.4);
  color: var(--jade-light);
}

.cs-mid.active {
  background: rgba(212, 168, 67, 0.3);
  color: var(--gold-light);
}

.cs-rec.active {
  background: rgba(194, 58, 43, 0.35);
  color: var(--cinnabar-light);
}

.cs-high.active {
  background: rgba(194, 58, 43, 0.6);
  color: #ff8888;
}
</style>
