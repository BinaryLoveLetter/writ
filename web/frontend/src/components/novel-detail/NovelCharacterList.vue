<template>
  <div id="section-characters" class="section gothic-card">
    <div class="section-header">
      <h3>👥 角色列表</h3>
      <router-link
        :to="{ path: '/characters', query: { novel_id: novelId } }"
        class="btn-gothic btn-small"
      >
        ➕ 添加角色
      </router-link>
    </div>

    <div v-if="characters.length === 0" class="empty-hint">
      <p>暂无角色，建议先创建主要角色再进行创作</p>
    </div>

    <div v-else class="character-grid">
      <div
        v-for="character in characters"
        :key="character.id"
        class="character-card-mini"
      >
        <div class="char-avatar">
          {{ character.name ? character.name[0] : "?" }}
        </div>
        <div class="char-info">
          <h4>{{ character.name }}</h4>
          <span class="char-role">{{ character.role }}</span>
          <p class="char-desc">{{ character.description }}</p>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
defineProps({
  novelId: { type: [String, Number], required: true },
  characters: { type: Array, default: () => [] },
});
</script>

<style scoped>
.section {
  margin-bottom: 20px;
  padding: 25px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.section-header h3 {
  color: var(--cinnabar);
  margin: 0;
}

.empty-hint {
  text-align: center;
  padding: 40px;
  color: var(--ink-medium);
  border: 2px dashed var(--border-cinnabar);
  border-radius: 8px;
}

.character-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(250px, 1fr));
  gap: 15px;
}

.character-card-mini {
  display: flex;
  gap: 12px;
  padding: 15px;
  background: var(--bg-tertiary);
  border: 1px solid var(--border-cinnabar);
  border-radius: 6px;
  transition: all 0.3s;
}

.character-card-mini:hover {
  border-color: var(--cinnabar);
  transform: translateY(-3px);
}

.char-avatar {
  width: 50px;
  height: 50px;
  background: linear-gradient(135deg, var(--cinnabar-dark), var(--cinnabar));
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
  font-weight: bold;
  color: var(--paper-white);
  flex-shrink: 0;
}

.char-info h4 {
  margin: 0 0 5px 0;
  color: var(--paper-white);
}

.char-role {
  display: inline-block;
  padding: 2px 8px;
  background: rgba(184, 50, 40, 0.2);
  border-radius: 3px;
  font-size: 12px;
  color: var(--cinnabar);
  margin-bottom: 5px;
}

.char-desc {
  margin: 0;
  font-size: 13px;
  color: var(--ink-medium);
  line-height: 1.5;
}

@media (max-width: 768px) {
  .character-grid {
    grid-template-columns: 1fr;
  }
}
</style>
