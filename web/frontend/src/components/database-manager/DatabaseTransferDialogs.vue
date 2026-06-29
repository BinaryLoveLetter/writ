<template>
  <div>
    <DatabaseActionDialog
      :model-value="showExportDialog"
      confirm-text="确认导出"
      title="📤 导出数据库"
      @confirm="$emit('confirm-export')"
      @update:model-value="$emit('update:show-export-dialog', $event)"
    >
      <div class="form-group">
        <label>导出路径（留空则导出到当前目录）</label>
        <input
          :value="exportPath"
          class="input-gothic"
          placeholder="例如: D:/exports/my_novel.db"
          @input="$emit('update:export-path', $event.target.value)"
        />
      </div>
    </DatabaseActionDialog>

    <DatabaseActionDialog
      :model-value="showImportDialog"
      confirm-text="确认导入"
      title="📥 导入数据库"
      @confirm="$emit('confirm-import')"
      @update:model-value="$emit('update:show-import-dialog', $event)"
    >
      <div class="form-group">
        <label>源文件路径</label>
        <input
          :value="importPath"
          class="input-gothic"
          placeholder="例如: D:/imports/other.db"
          @input="$emit('update:import-path', $event.target.value)"
        />
      </div>
      <p class="warning-text">⚠️ 导入前会自动备份当前数据库</p>
    </DatabaseActionDialog>

    <DatabaseActionDialog
      :model-value="showDeleteDialog"
      confirm-danger
      confirm-text="确认删除"
      title="⚠️ 确认删除"
      @confirm="$emit('confirm-delete')"
      @update:model-value="$emit('update:show-delete-dialog', $event)"
    >
      <p>确定要删除备份 "{{ deleteTarget }}" 吗？此操作不可恢复！</p>
    </DatabaseActionDialog>
  </div>
</template>

<script setup>
import DatabaseActionDialog from "./DatabaseActionDialog.vue";

defineProps({
  deleteTarget: {
    type: String,
    default: "",
  },
  exportPath: {
    type: String,
    default: "",
  },
  importPath: {
    type: String,
    default: "",
  },
  showDeleteDialog: {
    type: Boolean,
    default: false,
  },
  showExportDialog: {
    type: Boolean,
    default: false,
  },
  showImportDialog: {
    type: Boolean,
    default: false,
  },
});

defineEmits([
  "confirm-delete",
  "confirm-export",
  "confirm-import",
  "update:export-path",
  "update:import-path",
  "update:show-delete-dialog",
  "update:show-export-dialog",
  "update:show-import-dialog",
]);
</script>

<style scoped>
.form-group {
  margin-bottom: 20px;
}

.form-group label {
  display: block;
  color: var(--ink-light);
  margin-bottom: 8px;
  font-size: 14px;
}

.warning-text {
  color: var(--cinnabar);
  font-size: 13px;
  margin: 15px 0;
}
</style>
