<template>
  <div v-if="showDialog" class="modal-overlay" @click.self="$emit('close')">
    <div
      class="modal-content gothic-card"
      role="dialog"
      aria-modal="true"
      aria-label="添加伏笔"
    >
      <div class="modal-header">
        <h3>🎭 添加伏笔</h3>
        <button class="close-btn" aria-label="关闭" @click="$emit('close')">
          ×
        </button>
      </div>
      <div class="form-group">
        <label>伏笔描述</label>
        <textarea
          :value="newForeshadow.description"
          class="input-gothic"
          rows="3"
          placeholder="描述这个伏笔的内容..."
          @input="
            $emit('update-field', {
              field: 'description',
              value: $event.target.value,
            })
          "
        ></textarea>
      </div>
      <div class="form-group">
        <label>埋设章节</label>
        <input
          :value="newForeshadow.chapter_planted"
          type="number"
          class="input-gothic"
          min="1"
          @input="
            $emit('update-field', {
              field: 'chapter_planted',
              value: Number($event.target.value),
            })
          "
        />
      </div>
      <div class="form-group">
        <label>预计回收章节（可选）</label>
        <input
          :value="newForeshadow.expected_payoff_chapter"
          type="number"
          class="input-gothic"
          min="1"
          @input="
            $emit('update-field', {
              field: 'expected_payoff_chapter',
              value: $event.target.value ? Number($event.target.value) : null,
            })
          "
        />
      </div>
      <div class="form-group">
        <label>重要程度</label>
        <select
          :value="newForeshadow.importance"
          class="input-gothic"
          @change="
            $emit('update-field', {
              field: 'importance',
              value: $event.target.value,
            })
          "
        >
          <option value="high">🔴 高</option>
          <option value="normal">🟡 中</option>
          <option value="low">🟢 低</option>
        </select>
      </div>
      <div class="modal-footer">
        <button class="btn-gothic" aria-label="取消" @click="$emit('close')">
          取消
        </button>
        <button
          class="btn-gothic btn-primary"
          aria-label="创建伏笔"
          @click="$emit('create')"
        >
          创建
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
defineProps({
  showDialog: {
    type: Boolean,
    default: false,
  },
  newForeshadow: {
    type: Object,
    default: () => ({
      description: "",
      chapter_planted: 1,
      expected_payoff_chapter: null,
      importance: "normal",
    }),
  },
});

defineEmits(["close", "create", "update-field"]);
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.65);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.modal-content {
  width: min(560px, 92vw);
  max-height: 90vh;
  overflow-y: auto;
  padding: 20px;
}

.modal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
}

.modal-header h3 {
  margin: 0;
  color: var(--cinnabar);
}

.close-btn {
  background: transparent;
  border: none;
  color: var(--ink-light);
  font-size: 26px;
  cursor: pointer;
}

.form-group {
  margin-bottom: 14px;
}

.form-group label {
  display: block;
  margin-bottom: 6px;
  color: var(--ink-light);
  font-size: 13px;
}

.input-gothic {
  width: 100%;
}

textarea.input-gothic {
  resize: vertical;
}

.modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  margin-top: 20px;
  padding-top: 12px;
  border-top: 1px solid var(--border-ink);
}

.btn-primary {
  background: linear-gradient(135deg, var(--cinnabar-dark), var(--cinnabar));
  border-color: var(--cinnabar);
}
</style>
