<template>
  <section
    class="character-status-cards"
    data-testid="character-status-cards"
    aria-label="人物动态状态"
  >
    <div class="status-header">
      <h3 class="status-title">📡 人物动态状态</h3>
      <span class="status-hint">章节生成后自动提取，也可手动编辑</span>
    </div>

    <div v-if="loading" class="status-loading">加载中...</div>
    <div v-else-if="error" class="status-error">{{ error }}</div>
    <div v-else-if="!statusList.length" class="status-empty">
      暂无人物状态数据。生成章节后将自动提取。
    </div>

    <div v-else class="status-grid" data-testid="character-status-grid">
      <div
        v-for="item in statusList"
        :key="item.id"
        class="status-card"
        data-testid="character-status-card"
        :class="{ 'no-data': !item.has_dynamic_status }"
      >
        <div class="status-card-header">
          <span class="char-name">{{ item.name }}</span>
          <span class="char-role-badge">{{ item.role }}</span>
        </div>

        <div v-if="!item.has_dynamic_status" class="no-data-hint">
          <span>📭 暂无动态数据</span>
        </div>

        <template v-else>
          <div class="status-fields">
            <div v-if="item.status.current_goal" class="status-field">
              <span class="field-label">🎯 目标</span>
              <span class="field-value">{{ item.status.current_goal }}</span>
            </div>
            <div v-if="item.status.location" class="status-field">
              <span class="field-label">📍 地点</span>
              <span class="field-value">{{ item.status.location }}</span>
            </div>
            <div v-if="item.status.emotional_state" class="status-field">
              <span class="field-label">😶 情绪</span>
              <span
                class="field-value emotion-badge"
                :class="emotionClass(item.status.emotional_state)"
              >
                {{ item.status.emotional_state }}
              </span>
            </div>
            <div v-if="item.status.ability_status" class="status-field">
              <span class="field-label">⚔️ 状态</span>
              <span
                class="field-value ability-badge"
                :class="abilityClass(item.status.ability_status)"
              >
                {{ item.status.ability_status }}
              </span>
            </div>
            <div v-if="item.status.relationship_changes" class="status-field">
              <span class="field-label">🔗 关系</span>
              <span class="field-value">{{
                item.status.relationship_changes
              }}</span>
            </div>
          </div>

          <div class="status-meta">
            <span class="meta-source" :class="item.status.source">
              {{
                item.status.source === "auto_extracted" ? "🤖 自动" : "✍️ 手动"
              }}
            </span>
            <span v-if="item.status.chapter_number" class="meta-chapter">
              第{{ item.status.chapter_number }}章
            </span>
          </div>
        </template>
      </div>
    </div>
  </section>
</template>

<script setup>
import { ref, watch, onMounted } from "vue";
import axios from "../utils/axios";

const props = defineProps({
  novelId: { type: String, default: "" },
});

const statusList = ref([]);
const loading = ref(false);
const error = ref("");

function emotionClass(emotion) {
  const map = {
    愤怒: "emotion-anger",
    悲伤: "emotion-sad",
    恐惧: "emotion-fear",
    平静: "emotion-calm",
    激动: "emotion-excited",
    紧张: "emotion-nervous",
    坚定: "emotion-determined",
    消沉: "emotion-low",
  };
  return map[emotion] || "";
}

function abilityClass(status) {
  const map = {
    受伤: "ability-wound",
    突破: "ability-breakthrough",
    虚弱: "ability-weak",
    增强: "ability-boost",
  };
  return map[status] || "";
}

async function fetchStatus() {
  if (!props.novelId) {
    statusList.value = [];
    return;
  }
  loading.value = true;
  error.value = "";
  try {
    const { data } = await axios.get(`/characters/status/${props.novelId}`);
    if (data.success) {
      statusList.value = data.data || [];
    }
  } catch (err) {
    error.value = "加载状态失败";
    console.error("状态加载失败:", err);
  } finally {
    loading.value = false;
  }
}

watch(() => props.novelId, fetchStatus, { immediate: true });
</script>

<style scoped>
.character-status-cards {
  margin-top: 20px;
  padding: 16px;
  border: 1px solid var(--border-gold);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.14);
}

.status-header {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 14px;
}

.status-title {
  margin: 0;
  color: var(--gold-accent);
  font-size: 15px;
}

.status-hint {
  color: var(--ink-light);
  font-size: 12px;
}

.status-loading,
.status-empty,
.status-error {
  padding: 16px;
  text-align: center;
  color: var(--ink-light);
  font-size: 13px;
}

.status-error {
  color: var(--cinnabar-light);
}

.status-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 10px;
}

.status-card {
  padding: 10px 12px;
  border: 1px solid var(--border-ink);
  border-radius: 4px;
  background: rgba(0, 0, 0, 0.2);
}

.status-card.no-data {
  opacity: 0.6;
}

.status-card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
  padding-bottom: 6px;
  border-bottom: 1px solid var(--border-ink);
}

.char-name {
  font-weight: 600;
  color: var(--paper-white);
  font-size: 14px;
}

.char-role-badge {
  font-size: 11px;
  padding: 1px 8px;
  border-radius: 10px;
  background: rgba(212, 168, 67, 0.12);
  color: var(--gold-accent);
}

.no-data-hint {
  text-align: center;
  color: var(--ink-medium);
  font-size: 12px;
}

.status-fields {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.status-field {
  display: flex;
  align-items: baseline;
  gap: 6px;
  font-size: 13px;
}

.field-label {
  color: var(--ink-light);
  flex-shrink: 0;
  min-width: 56px;
  font-size: 12px;
}

.field-value {
  color: var(--ink-lighter);
  word-break: break-word;
}

.emotion-badge {
  padding: 1px 8px;
  border-radius: 10px;
  font-size: 12px;
}

.emotion-anger {
  background: rgba(201, 64, 50, 0.15);
  color: var(--cinnabar-light);
}
.emotion-sad {
  background: rgba(33, 150, 243, 0.15);
  color: #64b5f6;
}
.emotion-fear {
  background: rgba(156, 39, 176, 0.15);
  color: #ce93d8;
}
.emotion-calm {
  background: rgba(71, 161, 111, 0.15);
  color: var(--jade-light);
}
.emotion-excited {
  background: rgba(255, 152, 0, 0.15);
  color: #ffb74d;
}
.emotion-nervous {
  background: rgba(255, 235, 59, 0.15);
  color: #fff176;
}
.emotion-determined {
  background: rgba(63, 81, 181, 0.15);
  color: #7986cb;
}
.emotion-low {
  background: rgba(121, 85, 72, 0.15);
  color: #bcaaa4;
}

.ability-badge {
  padding: 1px 8px;
  border-radius: 10px;
  font-size: 12px;
}

.ability-wound {
  background: rgba(201, 64, 50, 0.2);
  color: var(--cinnabar-light);
}
.ability-breakthrough {
  background: rgba(71, 161, 111, 0.2);
  color: var(--jade-light);
}
.ability-weak {
  background: rgba(255, 152, 0, 0.2);
  color: #ffb74d;
}
.ability-boost {
  background: rgba(33, 150, 243, 0.2);
  color: #64b5f6;
}

.status-meta {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  margin-top: 8px;
  padding-top: 6px;
  border-top: 1px solid var(--border-ink);
  font-size: 11px;
  color: var(--ink-light);
}

.meta-source.auto_extracted {
  color: var(--jade-light);
}
.meta-source.manual {
  color: var(--gold-accent);
}

.meta-chapter {
  font-family: monospace;
}
</style>
