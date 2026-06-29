<template>
  <div class="character-grid" data-testid="character-grid">
    <div
      v-for="character in characters"
      :key="character.id"
      class="character-card gothic-card"
      data-testid="character-card"
    >
      <div class="card-actions">
        <button
          class="edit-btn"
          aria-label="编辑角色"
          @click="$emit('edit', character)"
        >
          ✎
        </button>
        <button
          class="delete-btn"
          aria-label="删除角色"
          @click="$emit('delete', character)"
        >
          ✕
        </button>
      </div>
      <div class="character-avatar" :class="character.role">
        {{ getRoleIcon(character.role) }}
      </div>
      <h3>{{ character.name }}</h3>
      <p class="character-role">{{ getRoleName(character.role) }}</p>
      <div class="character-info">
        <span v-if="character.gender">⚧ {{ character.gender }}</span>
        <span v-if="character.age">🎂 {{ character.age }}</span>
      </div>
      <p v-if="character.personality" class="character-personality">
        {{ character.personality.substring(0, 50)
        }}{{ character.personality.length > 50 ? "..." : "" }}
      </p>
    </div>
  </div>
</template>

<script setup>
defineProps({
  characters: {
    type: Array,
    required: true,
  },
});

defineEmits(["delete", "edit"]);

function getRoleIcon(role) {
  const icons = { protagonist: "🦸", antagonist: "🦹", supporting: "👤" };
  return icons[role] || "👤";
}

function getRoleName(role) {
  const names = { protagonist: "主角", antagonist: "反派", supporting: "配角" };
  return names[role] || role;
}
</script>

<style scoped>
.character-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 20px;
}

.character-card {
  text-align: center;
  transition: all 0.4s cubic-bezier(0.175, 0.885, 0.32, 1.275);
  position: relative;
}

.card-actions {
  position: absolute;
  top: 10px;
  right: 10px;
  display: flex;
  gap: 4px;
}

.edit-btn,
.delete-btn {
  background: none;
  border: none;
  color: #555;
  font-size: 16px;
  cursor: pointer;
  padding: 4px 8px;
  border-radius: 4px;
  transition: all 0.2s;
}

.edit-btn:hover {
  color: var(--gold-accent);
  background: rgba(212, 175, 55, 0.1);
}

.delete-btn:hover {
  color: #ff4444;
  background: rgba(255, 0, 0, 0.1);
}

.character-avatar {
  width: 80px;
  height: 80px;
  margin: 0 auto 15px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 40px;
  border: 3px solid var(--border-cinnabar);
  background: var(--bg-tertiary);
  transition: all 0.3s;
}

.character-card:hover .character-avatar {
  transform: scale(1.1) rotate(10deg);
  box-shadow: 0 0 20px rgba(220, 20, 60, 0.4);
}

.character-avatar.protagonist {
  border-color: var(--gold-accent);
  background: linear-gradient(
    135deg,
    rgba(212, 175, 55, 0.2),
    var(--bg-tertiary)
  );
}

.character-avatar.antagonist {
  border-color: var(--cinnabar);
  background: linear-gradient(
    135deg,
    rgba(184, 50, 40, 0.3),
    var(--bg-tertiary)
  );
}

.character-card h3 {
  color: var(--paper-white);
  margin-bottom: 8px;
  font-size: 20px;
}

.character-role {
  color: var(--cinnabar);
  font-size: 14px;
  margin-bottom: 10px;
  text-transform: uppercase;
  letter-spacing: 1px;
}

.character-info {
  display: flex;
  justify-content: center;
  gap: 15px;
  margin-bottom: 10px;
  font-size: 13px;
  color: var(--ink-light);
}

.character-personality {
  color: var(--ink-medium);
  font-size: 13px;
  line-height: 1.5;
  margin-top: 10px;
}
</style>
