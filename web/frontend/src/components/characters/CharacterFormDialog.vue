<template>
  <GothicModal
    :model-value="modelValue"
    :title="isEditing ? '编辑角色' : '创建新角色'"
    @update:model-value="$emit('update:modelValue', $event)"
  >
    <div class="form-group">
      <label>姓名 *</label>
      <input
        :value="formData.name"
        class="input-gothic"
        placeholder="角色姓名"
        @input="updateField('name', $event.target.value)"
      />
    </div>

    <div class="form-row">
      <div class="form-group">
        <label>角色类型</label>
        <select
          :value="formData.role"
          class="input-gothic"
          @change="updateField('role', $event.target.value)"
        >
          <option value="protagonist">主角</option>
          <option value="antagonist">反派</option>
          <option value="supporting">配角</option>
        </select>
      </div>

      <div class="form-group">
        <label>性别</label>
        <select
          :value="formData.gender"
          class="input-gothic"
          @change="updateField('gender', $event.target.value)"
        >
          <option value="">未指定</option>
          <option value="男">男</option>
          <option value="女">女</option>
          <option value="其他">其他</option>
        </select>
      </div>
    </div>

    <div class="form-group">
      <label>年龄</label>
      <input
        :value="formData.age"
        class="input-gothic"
        placeholder="例如：25岁"
        @input="updateField('age', $event.target.value)"
      />
    </div>

    <div class="form-group">
      <label>性格特点</label>
      <textarea
        :value="formData.personality"
        class="input-gothic"
        rows="3"
        placeholder="描述角色的性格特征..."
        @input="updateField('personality', $event.target.value)"
      ></textarea>
    </div>

    <div class="form-group">
      <label>外貌描述</label>
      <textarea
        :value="formData.appearance"
        class="input-gothic"
        rows="2"
        placeholder="描述角色的外貌..."
        @input="updateField('appearance', $event.target.value)"
      ></textarea>
    </div>

    <div class="form-group">
      <label>背景故事</label>
      <textarea
        :value="formData.background"
        class="input-gothic"
        rows="3"
        placeholder="角色的过往经历..."
        @input="updateField('background', $event.target.value)"
      ></textarea>
    </div>

    <div class="form-group">
      <label>人际关系</label>
      <textarea
        :value="formData.relationships"
        class="input-gothic"
        rows="2"
        placeholder="格式：角色名:关系类型；例如：张三:朋友；李四:敌人"
        @input="updateField('relationships', $event.target.value)"
      ></textarea>
    </div>

    <template #footer>
      <button class="btn-gothic" aria-label="保存" @click="$emit('save')">
        {{ isEditing ? "保存" : "创建" }}
      </button>
      <button
        class="btn-gothic cancel-btn"
        aria-label="取消"
        @click="$emit('close')"
      >
        取消
      </button>
    </template>
  </GothicModal>
</template>

<script setup>
import GothicModal from "../GothicModal.vue";

defineProps({
  formData: {
    type: Object,
    required: true,
  },
  isEditing: {
    type: Boolean,
    default: false,
  },
  modelValue: {
    type: Boolean,
    default: false,
  },
});

const emit = defineEmits([
  "close",
  "save",
  "update-field",
  "update:modelValue",
]);

function updateField(field, value) {
  emit("update-field", { field, value });
}
</script>

<style scoped>
.form-group {
  margin-bottom: 20px;
}

.form-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 15px;
}

.form-group label {
  display: block;
  color: var(--ink-light);
  margin-bottom: 8px;
  font-size: 14px;
}

.input-gothic {
  width: 100%;
}

textarea.input-gothic {
  resize: vertical;
  min-height: 60px;
}

.btn-gothic {
  padding: 10px 20px;
  background: var(--cinnabar-dark);
  border: 1px solid var(--cinnabar);
  color: var(--paper-light);
  border-radius: 4px;
  cursor: pointer;
  font-size: 14px;
  transition: all 0.3s;
}

.btn-gothic:hover:not(:disabled) {
  background: var(--cinnabar);
  box-shadow: 0 5px 15px rgba(194, 58, 43, 0.35);
}

.cancel-btn {
  border-color: var(--ink-medium);
}

@media (max-width: 768px) {
  .form-row {
    grid-template-columns: 1fr;
  }
}
</style>
