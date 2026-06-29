<template>
  <div class="multi-key-section gothic-card">
    <div class="form-header">
      <h3 class="cinnabar-text">⚡ 多API Key并行加速</h3>
      <div v-if="parallelInfo.enabled" class="parallel-badge">
        🟢 已启用 · {{ parallelInfo.writing_keys }}个Key ·
        {{ parallelInfo.writing_throughput || 0 }}次/分
      </div>
      <div v-else class="parallel-badge disabled">⚪ 未启用</div>
    </div>

    <p class="hint">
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

    <CustomApiKeySlotList
      :show-multi-keys="showMultiKeys"
      :slot-list="slotList"
      @provider-change="$emit('provider-change', $event)"
      @remove-slot="$emit('remove-slot', $event)"
    />

    <div class="multi-key-actions">
      <button class="btn-gothic btn-add-key" @click="$emit('add-slot')">
        ➕ 添加Key
      </button>

      <button
        class="btn-gothic btn-save-multi"
        :disabled="validSlotCount === 0"
        @click="$emit('save')"
      >
        💾 保存配置
      </button>
    </div>

    <CustomApiParallelStats :parallel-info="parallelInfo" />
  </div>
</template>

<script setup>
import CustomApiKeySlotList from "./CustomApiKeySlotList.vue";
import CustomApiParallelStats from "./CustomApiParallelStats.vue";

defineProps({
  parallelInfo: {
    type: Object,
    required: true,
  },
  showMultiKeys: {
    type: Boolean,
    default: false,
  },
  slotList: {
    type: Array,
    required: true,
  },
  totalThroughput: {
    type: Number,
    required: true,
  },
  validSlotCount: {
    type: Number,
    required: true,
  },
});

defineEmits(["add-slot", "remove-slot", "provider-change", "save"]);
</script>

<style scoped>
.multi-key-section {
  margin-top: 20px;
  padding: 24px;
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

.hint {
  color: var(--ink-medium);
  font-size: 12px;
  margin: 5px 0 16px;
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

.btn-save-multi {
  background: var(--jade-green);
  border-color: var(--jade-light);
  color: white;
}

.btn-save-multi:hover:not(:disabled) {
  background: var(--jade-light);
  box-shadow: 0 4px 12px rgba(45, 80, 22, 0.3);
}
</style>
