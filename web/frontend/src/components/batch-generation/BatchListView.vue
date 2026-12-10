<template>
  <div class="batch-list-view" data-testid="batch-list">
    <button
      class="btn-gothic btn-primary"
      data-testid="batch-create-new"
      @click="showCreate = true"
    >
      新建批次
    </button>

    <div class="batch-list-tools" data-testid="batch-list-tools">
      <label>
        状态
        <select
          v-model="statusFilter"
          class="gothic-select"
          data-testid="batch-status-filter"
          @change="$emit('load-batches')"
        >
          <option value="">全部</option>
          <option value="pending">待执行</option>
          <option value="running">运行中</option>
          <option value="paused">已暂停</option>
          <option value="completed">已完成</option>
          <option value="completed_with_issues">完成但有问题</option>
          <option value="failed">失败</option>
          <option value="cancelled">已取消</option>
        </select>
      </label>
      <button
        class="btn-gothic btn-small"
        data-testid="batch-cleanup-terminal"
        :disabled="loading"
        @click="$emit('cleanup')"
      >
        清理历史
      </button>
    </div>

    <div v-if="batches.length === 0 && !loading" class="batch-empty">
      暂无批次。点击"新建批次"开始批量生成。
    </div>

    <BatchCard
      v-for="batch in batches"
      :key="batch.batch_id"
      :batch="batch"
      :status-labels="statusLabels"
      @load-batch="$emit('load-batch', $event)"
      @delete-batch="$emit('delete-batch', $event)"
    />

    <BatchCreateForm
      v-if="showCreate"
      :loading="loading"
      :new-batch-name="newBatchName"
      :available-novels="availableNovels"
      :selected-novel-ids="selectedNovelIds"
      :item-configs="itemConfigs"
      :scale-presets="scalePresets"
      :batch-create-estimate="batchCreateEstimate"
      :needs-large-batch-confirmation="needsLargeBatchConfirmation"
      :create-guardrail-exceeded="createGuardrailExceeded"
      :confirm-large-batch="confirmLargeBatch"
      :can-submit-create-batch="canSubmitCreateBatch"
      @update:new-batch-name="$emit('update:newBatchName', $event)"
      @update:confirm-large-batch="$emit('update:confirmLargeBatch', $event)"
      @toggle-novel-selection="$emit('toggle-novel-selection', $event)"
      @apply-preset="(...args) => $emit('apply-preset', ...args)"
      @set-config="(...args) => $emit('set-config', ...args)"
      @cancel-create="$emit('cancel-create')"
      @submit-create="$emit('submit-create')"
    />
  </div>
</template>

<script setup>
import { computed } from "vue";
import BatchCard from "./BatchCard.vue";
import BatchCreateForm from "./BatchCreateForm.vue";

const props = defineProps({
  batches: { type: Array, required: true },
  loading: { type: Boolean, default: false },
  batchStatusFilter: { type: String, default: "" },
  showCreateForm: { type: Boolean, default: false },
  newBatchName: { type: String, default: "" },
  availableNovels: { type: Array, required: true },
  selectedNovelIds: { type: Array, required: true },
  itemConfigs: { type: Object, required: true },
  scalePresets: { type: Array, required: true },
  statusLabels: { type: Object, required: true },
  batchCreateEstimate: { type: Object, required: true },
  needsLargeBatchConfirmation: { type: Boolean, default: false },
  createGuardrailExceeded: { type: Boolean, default: false },
  confirmLargeBatch: { type: Boolean, default: false },
  canSubmitCreateBatch: { type: Boolean, default: false },
});

const emit = defineEmits([
  "update:batchStatusFilter",
  "update:showCreateForm",
  "update:newBatchName",
  "update:confirmLargeBatch",
  "load-batches",
  "cleanup",
  "load-batch",
  "delete-batch",
  "toggle-novel-selection",
  "apply-preset",
  "set-config",
  "cancel-create",
  "submit-create",
]);

const statusFilter = computed({
  get: () => props.batchStatusFilter,
  set: (value) => emit("update:batchStatusFilter", value),
});

const showCreate = computed({
  get: () => props.showCreateForm,
  set: (value) => emit("update:showCreateForm", value),
});
</script>

<style scoped>
.batch-list-view {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.batch-list-tools {
  display: flex;
  align-items: end;
  justify-content: space-between;
  gap: 0.75rem;
  flex-wrap: wrap;
  border: 1px solid var(--color-border, #444);
  border-radius: 6px;
  padding: 0.6rem 0.75rem;
}

.batch-list-tools label {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
  font-size: 0.8rem;
  color: var(--color-muted, #888);
}

.batch-empty {
  text-align: center;
  padding: 1.5rem;
  color: var(--color-muted, #888);
  font-size: 0.9rem;
}
</style>
