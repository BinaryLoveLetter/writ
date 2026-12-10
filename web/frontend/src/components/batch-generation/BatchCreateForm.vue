<template>
  <div class="batch-create-form gothic-card">
    <h4>新建批次</h4>
    <div class="form-row">
      <label>批次名称</label>
      <input
        :value="newBatchName"
        class="gothic-input"
        placeholder="例如: 第一卷批量生成"
        data-testid="batch-name-input"
        @input="$emit('update:new-batch-name', $event.target.value)"
      />
    </div>

    <div class="form-row">
      <label>选择小说</label>
      <div class="novel-select-list">
        <label
          v-for="novel in availableNovels"
          :key="novel.id"
          class="novel-select-item"
        >
          <input
            type="checkbox"
            :value="novel.id"
            :checked="selectedNovelIds.includes(novel.id)"
            @change="$emit('toggle-novel-selection', novel.id)"
          />
          <span>{{ novel.title }}</span>
          <small>{{ novel.chapter_count || 0 }}章</small>
        </label>
      </div>
      <div v-if="availableNovels.length === 0" class="form-hint">
        暂无可用小说，请先在"小说管理"中创建。
      </div>
    </div>

    <div
      v-for="nid in selectedNovelIds"
      :key="'cfg-' + nid"
      class="form-row novel-config"
    >
      <label>{{ getNovelName(nid) }} 配置</label>
      <div class="config-row">
        <select
          :value="itemConfigs[nid]?.scale || 'short_story'"
          class="gothic-select"
          @change="$emit('apply-preset', nid, $event.target.value)"
        >
          <option
            v-for="preset in scalePresets"
            :key="preset.value"
            :value="preset.value"
          >
            {{ preset.label }} - {{ preset.detail }}
          </option>
        </select>
      </div>
      <div class="config-row config-numbers">
        <label>
          章节数
          <input
            type="number"
            class="gothic-input config-number"
            min="1"
            max="500"
            :value="itemConfigs[nid]?.total_chapters || 67"
            @input="
              $emit(
                'set-config',
                nid,
                'total_chapters',
                parseInt($event.target.value) || 67,
              )
            "
          />
        </label>
        <label>
          章节长度
          <input
            type="number"
            class="gothic-input config-number"
            min="1000"
            max="8000"
            step="500"
            :value="itemConfigs[nid]?.chapter_length || 3000"
            @input="
              $emit(
                'set-config',
                nid,
                'chapter_length',
                parseInt($event.target.value) || 3000,
              )
            "
          />
        </label>
        <label>
          超时(秒)
          <input
            type="number"
            class="gothic-input config-number"
            min="60"
            max="3600"
            :value="itemConfigs[nid]?.chapter_timeout_seconds || 600"
            @input="
              $emit(
                'set-config',
                nid,
                'chapter_timeout_seconds',
                parseInt($event.target.value) || 600,
              )
            "
          />
        </label>
        <label>
          熔断间隔(章)
          <input
            type="number"
            class="gothic-input config-number"
            min="1"
            max="50"
            :value="itemConfigs[nid]?.runtime_integrity_check_interval || 1"
            @input="
              $emit(
                'set-config',
                nid,
                'runtime_integrity_check_interval',
                parseInt($event.target.value) || 1,
              )
            "
          />
        </label>
      </div>
    </div>

    <BatchCreateEstimate
      v-if="selectedNovelIds.length > 0"
      :batch-create-estimate="batchCreateEstimate"
      :needs-large-batch-confirmation="needsLargeBatchConfirmation"
      :create-guardrail-exceeded="createGuardrailExceeded"
      :confirm-large-batch="confirmLargeBatch"
      @update:confirm-large-batch="$emit('update:confirm-large-batch', $event)"
    />

    <div class="form-actions">
      <button
        class="btn-gothic btn-small"
        data-testid="batch-cancel-create"
        @click="$emit('cancel-create')"
      >
        取消
      </button>
      <button
        class="btn-gothic btn-primary btn-small"
        :disabled="!canSubmitCreateBatch"
        data-testid="batch-submit-create"
        @click="$emit('submit-create')"
      >
        {{ loading ? "创建中..." : "创建批次" }}
      </button>
    </div>
  </div>
</template>

<script setup>
import BatchCreateEstimate from "./BatchCreateEstimate.vue";

const props = defineProps({
  loading: { type: Boolean, default: false },
  newBatchName: { type: String, default: "" },
  availableNovels: { type: Array, required: true },
  selectedNovelIds: { type: Array, required: true },
  itemConfigs: { type: Object, required: true },
  scalePresets: { type: Array, required: true },
  batchCreateEstimate: { type: Object, required: true },
  needsLargeBatchConfirmation: { type: Boolean, default: false },
  createGuardrailExceeded: { type: Boolean, default: false },
  confirmLargeBatch: { type: Boolean, default: false },
  canSubmitCreateBatch: { type: Boolean, default: false },
});

defineEmits([
  "update:new-batch-name",
  "update:confirm-large-batch",
  "toggle-novel-selection",
  "apply-preset",
  "set-config",
  "cancel-create",
  "submit-create",
]);

function getNovelName(novelId) {
  const novel = props.availableNovels.find((n) => n.id === novelId);
  return novel?.title || novelId;
}
</script>

<style scoped>
.batch-create-form {
  padding: 1rem;
  margin-top: 0.5rem;
}

.batch-create-form h4 {
  margin: 0 0 0.75rem;
}

.form-row {
  margin-bottom: 0.75rem;
}

.form-row label {
  display: block;
  font-size: 0.85rem;
  margin-bottom: 0.25rem;
  color: var(--color-muted, #888);
}

.novel-select-list {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
  max-height: 200px;
  overflow-y: auto;
  border: 1px solid var(--color-border, #444);
  border-radius: 4px;
  padding: 0.5rem;
}

.novel-select-item {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  cursor: pointer;
  padding: 0.25rem 0;
}

.novel-select-item small {
  margin-left: auto;
  color: var(--color-muted, #888);
}

.form-hint {
  font-size: 0.8rem;
  color: var(--color-muted, #888);
  padding: 0.5rem 0;
}

.novel-config {
  border: 1px solid var(--color-border, #444);
  border-radius: 4px;
  padding: 0.5rem;
}

.config-row {
  margin-bottom: 0.4rem;
}

.config-numbers {
  display: flex;
  gap: 0.75rem;
  flex-wrap: wrap;
}

.config-numbers label {
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
  font-size: 0.8rem;
}

.config-number {
  width: 80px;
}

.form-actions {
  display: flex;
  gap: 0.5rem;
  justify-content: flex-end;
}
</style>
