<template>
  <div v-if="modelValue" class="modal-overlay" @click.self="$emit('close')">
    <div
      class="modal-content gothic-card"
      role="dialog"
      aria-modal="true"
      aria-label="从模板创建角色"
    >
      <div class="modal-header">
        <h3>📋 从模板创建角色</h3>
        <button class="close-btn" aria-label="关闭" @click="$emit('close')">
          ×
        </button>
      </div>
      <div class="form-group">
        <label>角色名称</label>
        <input
          :value="templateChar.name"
          class="input-gothic"
          placeholder="输入角色名称"
          @input="updateTemplateField('name', $event.target.value)"
        />
      </div>
      <div class="form-group">
        <label>选择模板</label>
        <div class="template-grid">
          <div
            v-for="template in templates"
            :key="template.key"
            class="template-card"
            :class="{ active: templateChar.template_key === template.key }"
            @click="updateTemplateField('template_key', template.key)"
          >
            <div class="tpl-role">{{ getTemplateRoleIcon(template.role) }}</div>
            <div class="tpl-label">{{ template.label }}</div>
          </div>
        </div>
      </div>
      <div class="modal-footer">
        <button class="btn-gothic" aria-label="取消" @click="$emit('close')">
          取消
        </button>
        <button
          class="btn-gothic btn-primary"
          :disabled="!templateChar.template_key || !templateChar.name"
          aria-label="创建"
          @click="$emit('create')"
        >
          📋 创建
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
defineProps({
  modelValue: {
    type: Boolean,
    default: false,
  },
  templateChar: {
    type: Object,
    required: true,
  },
  templates: {
    type: Array,
    default: () => [],
  },
});

const emit = defineEmits(["close", "create", "update-template-field"]);

function updateTemplateField(field, value) {
  emit("update-template-field", { field, value });
}

function getTemplateRoleIcon(role) {
  if (role === "protagonist") return "🦸";
  if (role === "antagonist") return "🦹";
  if (role === "mentor") return "🧙";
  return "🧑‍🤝‍🧑";
}
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.85);
  backdrop-filter: blur(6px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 9999;
}

.modal-content {
  width: 90%;
  max-width: 500px;
  max-height: 85vh;
  overflow-y: auto;
  padding: 24px;
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--border-gold);
}

.modal-header h3 {
  margin: 0;
  color: var(--cinnabar);
}

.close-btn {
  background: none;
  border: none;
  color: var(--ink-light);
  font-size: 28px;
  cursor: pointer;
  line-height: 1;
}

.close-btn:hover {
  color: var(--cinnabar);
}

.form-group {
  margin-bottom: 16px;
}

.form-group label {
  display: block;
  color: var(--paper-white);
  margin-bottom: 6px;
  font-size: 13px;
  font-weight: 600;
}

.input-gothic {
  width: 100%;
  padding: 10px 12px;
  background: var(--bg-dark);
  border: 1px solid var(--border-gold);
  border-radius: 4px;
  color: var(--paper-white);
  font-size: 14px;
  font-family: var(--font-primary);
  box-sizing: border-box;
}

.input-gothic:focus {
  outline: none;
  border-color: var(--gold-accent);
}

.modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  margin-top: 20px;
  padding-top: 12px;
  border-top: 1px solid var(--border-ink);
}

.template-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 10px;
}

.template-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 14px 8px;
  background: var(--bg-dark);
  border: 2px solid var(--border-gold);
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.3s;
  text-align: center;
}

.template-card:hover {
  border-color: var(--gold-accent);
  transform: translateY(-2px);
}

.template-card.active {
  border-color: var(--cinnabar);
  background: rgba(194, 58, 43, 0.12);
}

.tpl-role {
  font-size: 28px;
  margin-bottom: 6px;
}

.tpl-label {
  color: var(--paper-white);
  font-size: 13px;
  font-weight: 600;
}
</style>
