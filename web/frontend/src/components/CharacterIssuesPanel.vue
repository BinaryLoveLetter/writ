<template>
  <section
    class="character-issues-panel"
    data-testid="character-issues-panel"
    aria-label="人物一致性问题"
  >
    <div class="issues-header">
      <h3 class="issues-title">⚠️ 人物一致性待处理</h3>
      <div class="issues-actions">
        <button
          class="btn-gothic btn-sm"
          data-testid="character-issues-scan"
          :disabled="loading"
          @click="fetchIssues"
        >
          {{ loading ? "扫描中..." : "🔍 扫描问题" }}
        </button>
        <span v-if="summary" class="issues-summary">
          {{ summary.chapters_with_issues }}章有问题 /
          {{ summary.total_issues }}项
          <span v-if="summary.chapters_with_critical" class="critical-badge">
            {{ summary.chapters_with_critical }}项严重
          </span>
        </span>
      </div>
    </div>

    <div v-if="loading" class="issues-loading">扫描中，请稍候...</div>
    <div v-else-if="error" class="issues-error">{{ error }}</div>
    <div v-else-if="!scanned" class="issues-empty">
      点击"扫描问题"检测全部章节的人物一致性
    </div>
    <div v-else-if="!chapterList.length" class="issues-empty">
      ✅ 未发现人物一致性问题
    </div>

    <div v-else class="issues-list" data-testid="character-issues-list">
      <div
        v-for="ch in chapterList"
        :key="ch.chapter_number"
        class="issue-chapter"
        data-testid="character-issue-chapter"
        :class="{ 'has-critical': ch.has_critical }"
      >
        <div
          class="chapter-header"
          data-testid="character-issue-chapter-toggle"
          @click="ch._expanded = !ch._expanded"
        >
          <span class="chapter-label">
            第{{ ch.chapter_number }}章 {{ ch.title }}
          </span>
          <span class="chapter-badges">
            <span v-if="ch.has_critical" class="badge badge-critical"
              >严重</span
            >
            <span v-else class="badge badge-warning"
              >{{ ch.issues_count }}项</span
            >
          </span>
          <span class="expand-icon">{{ ch._expanded ? "▼" : "▶" }}</span>
        </div>

        <div v-if="ch._expanded" class="chapter-issues">
          <div
            v-for="(issue, idx) in ch.issues"
            :key="idx"
            class="issue-item"
            data-testid="character-issue-item"
            :class="'severity-' + issue.severity"
          >
            <div class="issue-meta">
              <span class="issue-type">{{ typeLabel(issue.type) }}</span>
              <span class="issue-severity" :class="issue.severity">
                {{ issue.severity === "critical" ? "🔴 严重" : "🟡 提醒" }}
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
                :disabled="generatingDraft"
                @click="generateDraft(ch, issue)"
              >
                {{
                  generatingDraft === ch.chapter_number + "-" + idx
                    ? "生成中..."
                    : "📝 生成修订草稿"
                }}
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <GothicModal v-model="showDraftModal" title="修订草稿预览" size="large">
      <div v-if="draftPreview.loading" class="draft-loading">
        正在生成修订草稿...
      </div>
      <div v-else-if="draftPreview.error" class="draft-error">
        {{ draftPreview.error }}
      </div>
      <div
        v-else
        class="draft-preview"
        data-testid="character-issue-draft-preview"
      >
        <div class="draft-info">
          <span>原文字数：{{ draftPreview.original_word_count }}</span>
          <span>草稿字数：{{ draftPreview.draft_word_count }}</span>
          <span class="draft-warning">⚠ 仅在确认后覆盖正文</span>
        </div>
        <div class="draft-diff">
          <div class="diff-header">修订草稿内容（仅修正人物一致性问题）</div>
          <pre
            class="draft-content"
            data-testid="character-issue-draft-content"
            >{{ draftPreview.draft_content }}</pre
          >
        </div>
        <div class="draft-actions">
          <button
            class="btn-gothic btn-confirm"
            data-testid="character-issue-apply"
            :disabled="applying"
            @click="applyDraft"
          >
            {{ applying ? "应用修订中..." : "✅ 确认应用修订" }}
          </button>
          <button class="btn-gothic btn-cancel" @click="showDraftModal = false">
            取消
          </button>
        </div>
        <div
          v-if="applyResult"
          class="apply-result"
          :class="applyResult.success ? 'success' : 'error'"
        >
          <p v-if="applyResult.success">
            ✅ 修订已应用！
            <span v-if="applyResult.revision_id">
              <button
                class="btn-link"
                data-testid="character-issue-rollback"
                @click="rollbackRevision(applyResult.revision_id)"
              >
                回滚
              </button>
            </span>
          </p>
          <p v-else>❌ {{ applyResult.error }}</p>
        </div>
      </div>
    </GothicModal>
  </section>
</template>

<script setup>
import { ref, computed } from "vue";
import axios from "../utils/axios";
import GothicModal from "./GothicModal.vue";

const props = defineProps({
  novelId: { type: String, default: "" },
});

const loading = ref(false);
const error = ref("");
const scanned = ref(false);
const summary = ref(null);
const chapterList = ref([]);
const generatingDraft = ref(null);
const applying = ref(false);
const showDraftModal = ref(false);
const draftPreview = ref({
  draft_content: "",
  original_word_count: 0,
  draft_word_count: 0,
  chapter_number: 0,
  issue_type: "",
  issue_description: "",
  loading: false,
  error: "",
});
const pendingApply = ref(null);
const applyResult = ref(null);

const TYPE_LABELS = {
  dead_character_active: "死亡角色行动",
  name_title_confusion: "称呼混乱",
  similar_name_proximity: "同姓角色混淆",
  relationship_reversal_no_foreshadowing: "关系反转无铺垫",
  ability_sudden_jump: "能力突然跳级",
  ability_multi_jump: "能力连跳",
  ability_sudden_loss: "能力突然跌落",
  personality_mutation: "性格突变",
  dynamic_state_conflict: "动态状态冲突",
};

function typeLabel(type) {
  return TYPE_LABELS[type] || type;
}

async function fetchIssues() {
  if (!props.novelId) return;
  loading.value = true;
  error.value = "";
  scanned.value = false;
  try {
    const { data } = await axios.get(
      `/chapters/character-issues/${props.novelId}`,
    );
    if (data.success) {
      const d = data.data;
      summary.value = {
        total_chapters: d.total_chapters,
        chapters_with_issues: d.chapters_with_issues,
        chapters_with_critical: d.chapters_with_critical,
        total_issues: d.total_issues,
      };
      chapterList.value = (d.chapters || [])
        .filter((ch) => ch.has_issues)
        .map((ch) => ({ ...ch, _expanded: false }));
      scanned.value = true;
    }
  } catch (err) {
    error.value = "扫描失败: " + (err.response?.data?.detail || err.message);
  } finally {
    loading.value = false;
  }
}

async function generateDraft(chapter, issue) {
  const key = chapter.chapter_number + "-" + chapter.issues.indexOf(issue);
  generatingDraft.value = key;
  draftPreview.value = { ...draftPreview.value, loading: true, error: "" };
  showDraftModal.value = true;

  try {
    const { data } = await axios.post(
      `/chapters/character-issues/${props.novelId}/revision-draft`,
      {
        chapter_number: chapter.chapter_number,
        issue_type: issue.type,
        issue_description: issue.description,
        confirm_llm: true,
      },
    );
    if (data.success) {
      const d = data.data;
      draftPreview.value = {
        draft_content: d.draft_content,
        original_word_count: d.original_word_count,
        draft_word_count: d.draft_word_count,
        chapter_number: d.chapter_number,
        issue_type: d.issue_type,
        issue_description: d.issue_description,
        loading: false,
        error: "",
      };
      pendingApply.value = d;
    }
  } catch (err) {
    draftPreview.value.loading = false;
    draftPreview.value.error =
      "生成失败: " + (err.response?.data?.detail || err.message);
  } finally {
    generatingDraft.value = null;
  }
}

async function applyDraft() {
  if (!pendingApply.value) return;
  applying.value = true;
  applyResult.value = null;

  try {
    const { data } = await axios.post(
      `/chapters/character-issues/${props.novelId}/revision-apply`,
      {
        chapter_number: pendingApply.value.chapter_number,
        draft_content: pendingApply.value.draft_content,
        confirm_apply: true,
      },
    );
    if (data.success) {
      applyResult.value = {
        success: true,
        revision_id: data.data.revision_id,
      };
      pendingApply.value = null;
    }
  } catch (err) {
    applyResult.value = {
      success: false,
      error: err.response?.data?.detail || err.message,
    };
  } finally {
    applying.value = false;
  }
}

async function rollbackRevision(revisionId) {
  try {
    await axios.post(`/chapters/revisions/${revisionId}/rollback`, {
      confirm_rollback: true,
    });
    applyResult.value = {
      success: true,
      revision_id: null,
      message: "已回滚",
    };
  } catch (err) {
    applyResult.value = {
      success: false,
      error: "回滚失败: " + (err.response?.data?.detail || err.message),
    };
  }
}
</script>

<style scoped>
.character-issues-panel {
  margin-top: 2rem;
  padding: 1.5rem;
  background: rgba(255, 255, 255, 0.03);
  border: 1px solid rgba(156, 39, 176, 0.3);
  border-radius: 8px;
}

.issues-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.75rem;
  margin-bottom: 1rem;
}

.issues-title {
  color: #ce93d8;
  margin: 0;
  font-size: 1.15rem;
}

.issues-actions {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.issues-summary {
  color: #aaa;
  font-size: 0.85rem;
}

.critical-badge {
  color: #ff6b6b;
  font-weight: 600;
}

.issues-loading,
.issues-error,
.issues-empty {
  color: #999;
  padding: 1rem;
  text-align: center;
  font-size: 0.9rem;
}

.issues-error {
  color: #ff6b6b;
}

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

.btn-confirm {
  border-color: #4caf50;
  color: #4caf50;
}

.btn-cancel {
  border-color: #888;
  color: #888;
}

.draft-loading,
.draft-error {
  padding: 2rem;
  text-align: center;
  color: #999;
}

.draft-error {
  color: #ff6b6b;
}

.draft-info {
  display: flex;
  gap: 1rem;
  margin-bottom: 1rem;
  font-size: 0.85rem;
  color: #aaa;
}

.draft-warning {
  color: #ff9800;
  font-weight: 600;
}

.draft-diff {
  margin-bottom: 1rem;
}

.diff-header {
  font-size: 0.85rem;
  color: #ce93d8;
  margin-bottom: 0.5rem;
}

.draft-content {
  max-height: 50vh;
  overflow-y: auto;
  padding: 1rem;
  background: rgba(0, 0, 0, 0.2);
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 6px;
  color: #ddd;
  font-size: 0.85rem;
  line-height: 1.6;
  white-space: pre-wrap;
  font-family: inherit;
}

.draft-actions {
  display: flex;
  gap: 0.75rem;
  margin-bottom: 1rem;
}

.apply-result {
  padding: 0.75rem;
  border-radius: 6px;
  font-size: 0.9rem;
}

.apply-result.success {
  background: rgba(76, 175, 80, 0.1);
  color: #4caf50;
}

.apply-result.error {
  background: rgba(255, 107, 107, 0.1);
  color: #ff6b6b;
}

.btn-link {
  background: none;
  border: none;
  color: #ff9800;
  text-decoration: underline;
  cursor: pointer;
  padding: 0;
  font-size: inherit;
}
</style>
