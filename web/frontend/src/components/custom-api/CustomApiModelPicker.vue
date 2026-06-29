<template>
  <div>
    <div v-if="hasProvider" class="form-group">
      <label>可用模型</label>
      <div class="model-list">
        <span
          v-for="availableModel in availableModels"
          :key="availableModel"
          class="model-tag"
          @click="$emit('select-model', availableModel)"
        >
          {{ availableModel }}
        </span>
      </div>
    </div>

    <div class="form-group">
      <label>选择模型</label>
      <select
        :value="model"
        class="input-gothic"
        @change="$emit('update-model', $event.target.value)"
      >
        <option value="">自动选择</option>
        <option
          v-for="availableModel in availableModels"
          :key="availableModel"
          :value="availableModel"
        >
          {{ availableModel }}
        </option>
      </select>
    </div>
  </div>
</template>

<script setup>
defineProps({
  availableModels: {
    type: Array,
    default: () => [],
  },
  hasProvider: {
    type: Boolean,
    default: false,
  },
  model: {
    type: String,
    default: "",
  },
});

defineEmits(["select-model", "update-model"]);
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
  letter-spacing: 1px;
}

.model-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 10px;
}

.model-tag {
  padding: 6px 12px;
  background: rgba(194, 58, 43, 0.15);
  border: 1px solid var(--border-gold);
  border-radius: 12px;
  font-size: 12px;
  color: var(--ink-light);
  cursor: pointer;
  transition: all 0.3s;
}

.model-tag:hover {
  background: var(--cinnabar-dark);
  color: var(--paper-light);
  border-color: var(--cinnabar);
}
</style>
