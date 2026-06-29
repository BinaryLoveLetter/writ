<template>
  <div class="ai-branch">
    <div v-if="loading" class="ref-loading">⏳ 加载分支数据...</div>
    <div v-else class="branch-content">
      <div v-if="branchChoices.length > 0" class="branch-choices">
        <h4>🔀 本章分支选择</h4>
        <div
          v-for="choice in branchChoices"
          :key="choice.choice_id"
          class="branch-choice-card"
          @click="$emit('apply-choice', choice.choice_id)"
        >
          <div class="choice-text">{{ choice.choice_text }}</div>
          <div class="choice-meta">
            <span class="choice-tone">{{ choice.tone }}</span>
            <span class="choice-effect">{{ choice.immediate_effect }}</span>
          </div>
          <div v-if="choice.hidden_variable_changes" class="choice-vars">
            <span
              v-for="(value, key) in choice.hidden_variable_changes"
              :key="key"
              class="var-tag"
              :class="value > 0 ? 'var-up' : 'var-down'"
            >
              {{ key }} {{ value > 0 ? "+" : "" }}{{ value }}
            </span>
          </div>
        </div>
      </div>
      <div v-else-if="currentChapter" class="branch-generate">
        <button
          class="btn-gothic btn-small"
          aria-label="生成分支"
          @click="$emit('generate-choices')"
        >
          🔀 生成分支选择
        </button>
      </div>
      <div v-if="branchStatus" class="branch-variables">
        <h4>📊 隐藏变量</h4>
        <div
          v-for="(value, key) in branchStatus.hidden_variables"
          :key="key"
          class="var-bar-item"
        >
          <span class="var-label">
            {{ branchStatus.variable_schemas?.[key]?.label || key }}
          </span>
          <div class="var-bar">
            <div
              class="var-fill"
              :style="{ width: Math.max(0, Math.min(100, value)) + '%' }"
            ></div>
          </div>
          <span class="var-value">{{ value }}</span>
        </div>
        <div
          v-if="
            branchStatus.recent_choices && branchStatus.recent_choices.length
          "
          class="recent-choices"
        >
          <h5>最近选择</h5>
          <div
            v-for="(recentChoice, index) in branchStatus.recent_choices"
            :key="index"
            class="recent-choice-item"
          >
            第{{ recentChoice.chapter }}章: {{ recentChoice.choice_text }}
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
defineProps({
  loading: { type: Boolean, default: false },
  branchChoices: { type: Array, required: true },
  branchStatus: { type: Object, default: null },
  currentChapter: { type: Object, default: null },
});

defineEmits(["apply-choice", "generate-choices"]);
</script>

<style scoped>
.ai-branch {
  max-height: 400px;
  overflow-y: auto;
}

.branch-choice-card {
  padding: 10px;
  margin-bottom: 8px;
  border: 1px solid var(--border-color, #333);
  border-radius: 6px;
  cursor: pointer;
  transition: border-color 0.2s;
}

.branch-choice-card:hover {
  border-color: #d4a017;
}

.choice-text {
  font-size: 13px;
  color: var(--text-primary, #ddd);
  margin-bottom: 4px;
}

.choice-meta {
  display: flex;
  gap: 8px;
  font-size: 11px;
  color: var(--text-secondary, #aaa);
  margin-bottom: 4px;
}

.choice-tone {
  background: rgba(212, 160, 23, 0.15);
  color: #d4a017;
  padding: 1px 6px;
  border-radius: 3px;
}

.choice-vars {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}

.var-tag {
  font-size: 10px;
  padding: 1px 5px;
  border-radius: 3px;
}

.var-up {
  background: rgba(40, 167, 69, 0.15);
  color: #28a745;
}

.var-down {
  background: rgba(220, 53, 69, 0.15);
  color: #dc3545;
}

.branch-variables {
  margin-top: 12px;
  padding-top: 8px;
  border-top: 1px solid var(--border-color, #333);
}

.branch-variables h4 {
  font-size: 13px;
  margin-bottom: 8px;
}

.var-bar-item {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
}

.var-label {
  font-size: 11px;
  color: var(--text-secondary, #aaa);
  width: 50px;
  text-align: right;
}

.var-bar {
  flex: 1;
  height: 6px;
  background: var(--bg-tertiary, #1a1a1a);
  border-radius: 3px;
  overflow: hidden;
}

.var-fill {
  height: 100%;
  background: linear-gradient(90deg, #d4a017, #28a745);
  border-radius: 3px;
  transition: width 0.3s;
}

.var-value {
  font-size: 11px;
  color: var(--text-secondary, #aaa);
  width: 30px;
}

.recent-choices h5 {
  font-size: 12px;
  margin: 8px 0 4px;
  color: var(--text-secondary, #aaa);
}

.recent-choice-item {
  font-size: 11px;
  color: var(--text-secondary, #aaa);
  padding: 2px 0;
}

.ref-loading {
  text-align: center;
  padding: 12px;
  color: var(--ink-light);
  font-size: 12px;
}
</style>
