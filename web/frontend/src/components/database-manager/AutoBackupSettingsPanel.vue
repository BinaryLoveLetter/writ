<template>
  <div class="auto-backup-settings gothic-card">
    <h3 style="color: var(--cinnabar); margin-bottom: 20px">⚙️ 自动备份设置</h3>

    <div class="settings-form">
      <div class="form-group">
        <label>
          <input
            :checked="settings.enabled"
            type="checkbox"
            @change="updateSetting('enabled', $event.target.checked)"
          />
          启用自动备份
        </label>
      </div>

      <div v-if="settings.enabled" class="form-group">
        <label>备份频率</label>
        <select
          :value="settings.frequency"
          class="input-gothic"
          @change="updateSetting('frequency', $event.target.value)"
        >
          <option value="daily">每天</option>
          <option value="weekly">每周</option>
          <option value="monthly">每月</option>
        </select>
      </div>

      <div v-if="settings.enabled" class="form-group">
        <label>备份时间</label>
        <input
          :value="settings.time"
          type="time"
          class="input-gothic"
          @input="updateSetting('time', $event.target.value)"
        />
      </div>

      <div v-if="settings.enabled" class="form-group">
        <label>保留策略</label>
        <select
          :value="settings.retention_days"
          class="input-gothic"
          @change="updateSetting('retention_days', Number($event.target.value))"
        >
          <option :value="7">保留7天</option>
          <option :value="30">保留30天</option>
          <option :value="90">保留90天</option>
          <option :value="365">保留1年</option>
        </select>
      </div>

      <button class="btn-gothic" @click="$emit('save')">💾 保存设置</button>
    </div>
  </div>
</template>

<script setup>
const props = defineProps({
  settings: {
    type: Object,
    required: true,
  },
});

const emit = defineEmits(["save", "update:settings"]);

function updateSetting(field, value) {
  emit("update:settings", {
    ...props.settings,
    [field]: value,
  });
}
</script>

<style scoped>
.auto-backup-settings {
  margin-bottom: 30px;
}

.settings-form {
  max-width: 600px;
}

.form-group {
  margin-bottom: 20px;
}

.form-group label {
  display: block;
  color: var(--ink-light);
  margin-bottom: 8px;
  font-size: 14px;
}

.form-group input[type="checkbox"] {
  margin-right: 8px;
}
</style>
