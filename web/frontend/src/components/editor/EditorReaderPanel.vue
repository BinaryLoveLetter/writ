<template>
  <div class="ai-reader-sim">
    <div v-if="loading" class="ref-loading">⏳ 模拟读者阅读中...</div>
    <div v-else-if="readerResult" class="reader-content">
      <div class="reader-overview">
        <div class="reader-avg-score">
          平均分: {{ readerResult.average_score }}/10
        </div>
        <div class="reader-continue-rate">
          续读率: {{ continueRatePercent }}%
        </div>
      </div>

      <div
        v-if="readerResult.top_concerns && readerResult.top_concerns.length"
        class="reader-concerns"
      >
        <h4>⚠️ 共性问题</h4>
        <div
          v-for="(concern, index) in readerResult.top_concerns"
          :key="index"
          class="concern-item"
        >
          {{ concern }}
        </div>
      </div>

      <div
        v-for="(profile, key) in readerResult.profiles"
        :key="key"
        class="reader-profile-card"
      >
        <div class="profile-header">
          <span class="profile-name">{{ profile.profile_name }}</span>
          <span class="profile-score" :class="getScoreClass(profile.score)">
            {{ profile.score }}/10
          </span>
        </div>
        <div class="profile-continue">续读: {{ profile.will_continue }}</div>
        <div v-if="profile.favorite_part" class="profile-fav">
          👍 {{ profile.favorite_part.slice(0, 60) }}
        </div>
        <div v-if="profile.least_favorite" class="profile-least">
          👎 {{ profile.least_favorite.slice(0, 60) }}
        </div>
        <div
          v-if="profile.concerns && profile.concerns.length"
          class="profile-concerns"
        >
          <span
            v-for="(concern, index) in profile.concerns.slice(0, 3)"
            :key="index"
            class="concern-tag"
          >
            {{ concern }}
          </span>
        </div>
        <div v-if="profile.one_liner" class="profile-one-liner">
          💬 "{{ profile.one_liner }}"
        </div>
      </div>
    </div>

    <div v-else class="ref-empty">
      <button
        class="btn-gothic btn-small"
        aria-label="模拟读者"
        @click="$emit('load-reader-sim')"
      >
        🎭 开始模拟
      </button>
    </div>
  </div>
</template>

<script setup>
import { computed } from "vue";

const props = defineProps({
  loading: {
    type: Boolean,
    default: false,
  },
  readerResult: {
    type: Object,
    default: null,
  },
});

defineEmits(["load-reader-sim"]);

const continueRatePercent = computed(() =>
  ((props.readerResult?.continue_rate || 0) * 100).toFixed(0),
);

function getScoreClass(score) {
  if (score >= 7) return "score-good";
  if (score >= 5) return "score-ok";
  return "score-bad";
}
</script>

<style scoped>
.ai-reader-sim {
  max-height: 400px;
  overflow-y: auto;
}

.reader-overview {
  display: flex;
  gap: 16px;
  margin-bottom: 12px;
  padding: 10px;
  background: var(--bg-tertiary, #1a1a1a);
  border-radius: 6px;
  text-align: center;
}

.reader-avg-score {
  font-size: 18px;
  font-weight: bold;
  color: #d4a017;
}

.reader-continue-rate {
  font-size: 14px;
  color: var(--text-secondary, #aaa);
}

.reader-concerns h4 {
  font-size: 13px;
  margin: 8px 0 4px;
}

.concern-item {
  padding: 4px 8px;
  font-size: 12px;
  color: var(--text-secondary, #aaa);
  border-left: 2px solid #ffc107;
  margin-bottom: 3px;
}

.reader-profile-card {
  padding: 10px;
  margin-bottom: 8px;
  border: 1px solid var(--border-color, #333);
  border-radius: 6px;
}

.profile-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 6px;
}

.profile-name {
  font-weight: bold;
  font-size: 14px;
}

.profile-score {
  font-weight: bold;
  font-size: 16px;
}

.profile-score.score-good {
  color: #28a745;
}

.profile-score.score-ok {
  color: #ffc107;
}

.profile-score.score-bad {
  color: #dc3545;
}

.profile-continue {
  font-size: 12px;
  color: var(--text-secondary, #aaa);
  margin-bottom: 4px;
}

.profile-fav,
.profile-least {
  font-size: 11px;
  color: var(--text-secondary, #aaa);
  margin-bottom: 3px;
}

.profile-concerns {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  margin: 4px 0;
}

.concern-tag {
  font-size: 10px;
  padding: 2px 6px;
  background: rgba(255, 193, 7, 0.15);
  border-radius: 3px;
  color: #ffc107;
}

.profile-one-liner {
  font-size: 11px;
  font-style: italic;
  color: var(--text-secondary, #aaa);
  margin-top: 4px;
}
</style>
