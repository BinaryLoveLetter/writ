<template>
  <div
    class="modal-overlay"
    @click.self="$emit('close')"
    @keydown.escape="$emit('close')"
  >
    <div
      class="modal-content gothic-card"
      role="dialog"
      aria-modal="true"
      aria-label="一键生成全书"
    >
      <h3 class="cinnabar-text" style="margin-bottom: 16px">🚀 一键生成全书</h3>

      <DashboardQuickGenerateSelect
        v-if="quickGenStep === 'select'"
        :recent-novels="recentNovels"
        @create-new="$emit('update-step', 'create')"
        @start-generate="$emit('start-generate', $event)"
      />

      <DashboardQuickGenerateCreateForm
        v-if="quickGenStep === 'create'"
        :preset-genres="presetGenres"
        :quick-novel="quickNovel"
        @back="$emit('update-step', 'select')"
        @create-and-generate="$emit('create-and-generate')"
        @toggle-genre="$emit('toggle-genre', $event)"
        @update-quick-novel-field="
          (field, value) => $emit('update-quick-novel-field', field, value)
        "
      />

      <div v-if="quickGenStep === 'select'" class="modal-actions">
        <button class="btn-gothic" @click="$emit('close')">关闭</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import DashboardQuickGenerateCreateForm from "./DashboardQuickGenerateCreateForm.vue";
import DashboardQuickGenerateSelect from "./DashboardQuickGenerateSelect.vue";

defineProps({
  quickGenStep: {
    type: String,
    required: true,
  },
  recentNovels: {
    type: Array,
    default: () => [],
  },
  quickNovel: {
    type: Object,
    required: true,
  },
  presetGenres: {
    type: Array,
    default: () => [],
  },
});

defineEmits([
  "close",
  "update-step",
  "start-generate",
  "update-quick-novel-field",
  "toggle-genre",
  "create-and-generate",
]);
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.88);
  backdrop-filter: blur(8px);
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 1000;
}

.modal-content {
  max-width: 500px;
  width: 90%;
  padding: 28px;
}

.modal-actions {
  display: flex;
  gap: 12px;
  justify-content: flex-end;
  margin-top: 24px;
}
</style>
