<template>
  <div class="import-export-section">
    <h3 style="color: var(--cinnabar); margin-bottom: 20px">📤 导入导出</h3>

    <div class="action-cards">
      <div class="action-card gothic-card" @click="$emit('open-export')">
        <div class="card-icon">📤</div>
        <h4>导出数据库</h4>
        <p>将数据库导出到指定位置</p>
      </div>

      <div class="action-card gothic-card" @click="$emit('open-import')">
        <div class="card-icon">📥</div>
        <h4>导入数据库</h4>
        <p>从外部文件导入数据库</p>
      </div>
    </div>
  </div>
</template>

<script setup>
defineEmits(["open-export", "open-import"]);
</script>

<style scoped>
.import-export-section {
  margin-bottom: 30px;
}

.action-cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 15px;
}

.action-card {
  text-align: center;
  padding: 30px 20px;
  cursor: pointer;
  transition: all 0.3s;
}

.action-card:hover {
  transform: translateY(-5px);
  border-color: var(--cinnabar);
  box-shadow: var(--shadow-cinnabar);
}

.card-icon {
  font-size: 48px;
  margin-bottom: 15px;
}

.action-card h4 {
  color: var(--paper-white);
  margin-bottom: 10px;
}

.action-card p {
  color: var(--ink-medium);
  font-size: 13px;
}

@media (max-width: 768px) {
  .action-cards {
    grid-template-columns: 1fr;
  }
}
</style>
