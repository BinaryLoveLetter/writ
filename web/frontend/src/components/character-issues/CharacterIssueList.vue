<template>
  <div class="issues-list" data-testid="character-issues-list">
    <div
      v-for="chapter in chapters"
      :key="chapter.chapter_number"
      class="issue-chapter"
      data-testid="character-issue-chapter"
      :class="{ 'has-critical': chapter.has_critical }"
    >
      <div
        class="chapter-header"
        data-testid="character-issue-chapter-toggle"
        @click="$emit('toggle-chapter', chapter)"
      >
        <span class="chapter-label">
          第{{ chapter.chapter_number }}章 {{ chapter.title }}
        </span>
        <span class="chapter-badges">
          <span v-if="chapter.has_critical" class="badge badge-critical">
            严重
          </span>
          <span v-else class="badge badge-warning">
            {{ chapter.issues_count }}项
          </span>
        </span>
        <span class="expand-icon">{{ chapter._expanded ? "▼" : "▶" }}</span>
      </div>

      <div v-if="chapter._expanded" class="chapter-issues">
        <div
          v-for="(issue, index) in chapter.issues"
          :key="index"
          class="issue-item"
          data-testid="character-issue-item"
          :class="'severity-' + issue.severity"
        >
          <div class="issue-meta">
            <span class="issue-type">{{ typeLabel(issue.type) }}</span>
            <span class="issue-severity" :class="issue.severity">
              {{ severityLabel(issue.severity) }}
            </span>
          </div>
          <p class="issue-desc">{{ issue.description }}</p>
          <p v-if="issue.suggestion" class="issue-suggestion">
            💡 {{ issue.suggestion }}
          </p>

          <div class="issue-actions">
            <button
              class="btn-gothic btn-xs"
              data-testid="character-issue-draft"
              :disabled="Boolean(generatingDraft)"
              @click="$emit('generate-draft', chapter, issue)"
            >
              {{
                generatingDraft === issueDraftKey(chapter, issue)
                  ? "生成中..."
                  : "📝 生成修订草稿"
              }}
            </button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import {
  issueDraftKey,
  severityLabel,
  typeLabel,
} from "../../utils/characterIssuesView";

defineProps({
  chapters: { type: Array, required: true },
  generatingDraft: { type: String, default: null },
});

defineEmits(["toggle-chapter", "generate-draft"]);
</script>

<style scoped>
.issues-list {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  max-height: 60vh;
  overflow-y: auto;
}

.issue-chapter {
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 6px;
  overflow: hidden;
}

.issue-chapter.has-critical {
  border-color: rgba(255, 107, 107, 0.3);
}

.chapter-header {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.75rem;
  cursor: pointer;
  background: rgba(255, 255, 255, 0.02);
  transition: background 0.2s;
}

.chapter-header:hover {
  background: rgba(255, 255, 255, 0.05);
}

.chapter-label {
  flex: 1;
  color: #ddd;
  font-weight: 500;
}

.chapter-badges {
  display: flex;
  gap: 0.35rem;
}

.badge {
  padding: 0.15rem 0.5rem;
  border-radius: 4px;
  font-size: 0.75rem;
  font-weight: 600;
}

.badge-critical {
  background: rgba(255, 107, 107, 0.2);
  color: #ff6b6b;
  border: 1px solid rgba(255, 107, 107, 0.3);
}

.badge-warning {
  background: rgba(255, 193, 7, 0.15);
  color: #ffc107;
  border: 1px solid rgba(255, 193, 7, 0.25);
}

.expand-icon {
  color: #888;
  font-size: 0.7rem;
}

.chapter-issues {
  padding: 0.5rem 0.75rem 0.75rem;
  border-top: 1px solid rgba(255, 255, 255, 0.05);
}

.issue-item {
  padding: 0.75rem;
  margin-bottom: 0.5rem;
  border-radius: 6px;
  background: rgba(255, 255, 255, 0.02);
}

.issue-item.severity-critical {
  border-left: 3px solid #ff6b6b;
}

.issue-item.severity-warning {
  border-left: 3px solid #ffc107;
}

.issue-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 0.35rem;
}

.issue-type {
  font-size: 0.8rem;
  color: #ce93d8;
  font-weight: 600;
}

.issue-severity {
  font-size: 0.75rem;
}

.issue-desc {
  color: #ddd;
  font-size: 0.9rem;
  margin: 0.25rem 0;
}

.issue-suggestion {
  color: #8bc34a;
  font-size: 0.8rem;
  margin: 0.25rem 0;
}

.issue-actions {
  margin-top: 0.5rem;
}

.btn-xs {
  padding: 0.25rem 0.6rem;
  font-size: 0.78rem;
}
</style>
