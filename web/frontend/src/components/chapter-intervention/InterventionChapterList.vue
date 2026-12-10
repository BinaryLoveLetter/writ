<template>
  <div v-if="chapters.length" class="intervention-list">
    <div
      v-for="chapter in chapters"
      :key="chapter.chapter_id"
      class="intervention-row"
      :class="chapter.priority"
    >
      <div class="chapter-main">
        <div class="chapter-line">
          <span class="priority-badge">{{
            priorityText(chapter.priority)
          }}</span>
          <strong>#{{ chapter.chapter_number }} {{ chapter.title }}</strong>
        </div>
        <div class="chapter-meta">
          <span>
            {{ chapter.word_count || 0 }}/{{ chapter.target_words || 0 }} 字
          </span>
          <span>
            {{
              chapter.has_self_check
                ? `自检 ${chapter.self_check_rating || "已完成"}`
                : "未自检"
            }}
          </span>
          <span v-if="chapter.issue_count">
            {{ chapter.issue_count }} 个发布问题
          </span>
        </div>
        <div v-if="chapter.issues?.length" class="issue-hints">
          <span
            v-for="issue in chapter.issues.slice(0, 2)"
            :key="`${chapter.chapter_number}-${issue.code}`"
          >
            {{ issue.code }}：{{ issue.suggestion || issue.message }}
          </span>
        </div>
      </div>

      <div class="chapter-actions">
        <button
          class="btn-gothic btn-small btn-primary"
          @click="$emit('open-chapter', chapter.chapter_number)"
        >
          编辑
        </button>
        <button
          class="btn-gothic btn-small"
          @click="$emit('run-checklist', chapter.chapter_number)"
        >
          清单
        </button>
        <button
          class="btn-gothic btn-small"
          @click="$emit('run-quality-check', chapter.chapter_number)"
        >
          审计
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { priorityText } from "../../utils/chapterInterventionView";

defineProps({
  chapters: { type: Array, required: true },
});

defineEmits(["open-chapter", "run-checklist", "run-quality-check"]);
</script>

<style scoped>
.intervention-list {
  display: grid;
  gap: 10px;
}

.intervention-row {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 14px;
  padding: 13px 14px;
  border-left: 3px solid var(--border-gold);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.18);
}

.intervention-row.blocker {
  border-left-color: #ef5350;
}

.intervention-row.warning {
  border-left-color: #ffc107;
}

.intervention-row.ready {
  border-left-color: #4caf50;
}

.chapter-line {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}

.priority-badge {
  padding: 2px 7px;
  border-radius: 999px;
  color: var(--paper-white);
  background: rgba(255, 255, 255, 0.12);
  font-size: 12px;
}

.chapter-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  color: var(--ink-light);
  font-size: 12px;
}

.issue-hints {
  display: grid;
  gap: 4px;
  margin-top: 8px;
  color: #ffc107;
  font-size: 12px;
}

.chapter-actions {
  display: flex;
  align-items: center;
  gap: 6px;
}

@media (max-width: 720px) {
  .intervention-row {
    grid-template-columns: 1fr;
  }

  .chapter-actions {
    justify-content: flex-start;
  }
}
</style>
