<template>
  <div
    v-if="show"
    class="modal-overlay"
    @click.self="$emit('close')"
    @keydown.escape="$emit('close')"
  >
    <div
      class="modal-content gothic-card"
      role="dialog"
      aria-modal="true"
      aria-label="存储管理"
    >
      <h3 class="cinnabar-text">💾 存储管理</h3>

      <div v-if="storageStats" class="storage-info-section">
        <div class="storage-stats">
          <span>📊 总条目: {{ storageStats.total_refs || 0 }}</span>
          <span>📁 文件存储: {{ storageStats.file_stored || 0 }} 部</span>
          <span>💾 数据库存储: {{ storageStats.db_stored || 0 }} 部</span>
          <span>📦 总大小: {{ totalSizeMb }} MB</span>
        </div>
      </div>

      <div class="storage-section storage-section-spaced">
        <h4>📦 数据迁移</h4>
        <p>
          将数据库中的全文数据迁移到文件系统，减少数据库体积，提升查询性能。迁移后原文仍可正常访问。
        </p>
        <button
          class="btn-gothic btn-small migrate-btn"
          :disabled="migrating"
          @click="$emit('migrate-to-files')"
        >
          {{ migrating ? "⏳ 迁移中..." : "🔄 执行迁移" }}
        </button>
        <div v-if="migrateResult" class="result-text">
          ✅ {{ migrateResult.message }}
        </div>
      </div>

      <div class="storage-section">
        <h4>⚙️ 存储策略</h4>
        <p>对已分析的参考小说应用存储策略，控制全文数据的保留方式。</p>
        <div class="policy-actions">
          <button
            class="btn-gothic btn-small keep-btn"
            :disabled="applyingPolicy"
            @click="$emit('apply-storage-policy', 'keep')"
          >
            📚 保留全文
          </button>
          <button
            class="btn-gothic btn-small compress-btn"
            :disabled="applyingPolicy"
            @click="$emit('apply-storage-policy', 'compress')"
          >
            🗜️ 压缩存储
          </button>
          <button
            class="btn-gothic btn-small purge-btn"
            :disabled="applyingPolicy"
            @click="$emit('apply-storage-policy', 'purge')"
          >
            🗑️ 清除全文
          </button>
        </div>
        <div class="policy-help">
          <span>
            📚 保留 = 保留原文 | 🗜️ 压缩 = 仅保留摘要+风格 | 🗑️ 清除 =
            仅保留元数据
          </span>
        </div>
        <div v-if="policyResult" class="result-text">
          ✅ {{ policyResult.message }}
        </div>
      </div>

      <div class="modal-actions">
        <button class="btn-gothic close-action" @click="$emit('close')">
          关闭
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from "vue";

const props = defineProps({
  show: { type: Boolean, default: false },
  storageStats: { type: Object, default: null },
  migrating: { type: Boolean, default: false },
  migrateResult: { type: Object, default: null },
  applyingPolicy: { type: Boolean, default: false },
  policyResult: { type: Object, default: null },
});

defineEmits(["close", "migrate-to-files", "apply-storage-policy"]);

const totalSizeMb = computed(() =>
  (props.storageStats?.total_size_mb || 0).toFixed(1),
);
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgb(10 6 20 / 82%);
  backdrop-filter: blur(4px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
  padding: 20px;
}

.modal-content {
  max-width: 620px;
  width: min(100%, 620px);
  max-height: 86vh;
  overflow-y: auto;
  padding: 24px;
}

.cinnabar-text {
  margin-bottom: 16px;
}

.storage-info-section {
  margin-bottom: 16px;
  padding: 12px;
  border: 1px solid rgb(201 162 74 / 24%);
  border-radius: 8px;
  background: rgb(255 255 255 / 4%);
}

.storage-stats {
  display: flex;
  gap: 16px;
  flex-wrap: wrap;
  font-size: 13px;
  color: var(--ink-light);
}

.storage-section {
  padding: 14px;
  border: 1px solid rgb(255 255 255 / 10%);
  border-radius: 8px;
  background: rgb(255 255 255 / 3%);
}

.storage-section-spaced {
  margin-bottom: 20px;
}

.storage-section h4 {
  color: var(--gold-light);
  margin-bottom: 10px;
  font-size: 14px;
}

.storage-section p {
  color: var(--ink-light);
  font-size: 12px;
  margin-bottom: 10px;
  line-height: 1.6;
}

.policy-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin-bottom: 10px;
}

.policy-help {
  font-size: 11px;
  color: var(--ink-medium);
  margin-bottom: 8px;
}

.result-text {
  margin-top: 8px;
  font-size: 12px;
  color: var(--jade-light);
}

.migrate-btn {
  border-color: #2196f3;
}

.keep-btn {
  border-color: #4caf50;
}

.compress-btn {
  border-color: #ff9800;
}

.purge-btn {
  border-color: #f44336;
}

.modal-actions {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  margin-top: 20px;
}

.close-action {
  border-color: var(--ink-medium);
}
</style>
