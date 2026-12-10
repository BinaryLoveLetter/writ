<template>
  <section
    class="character-issues-panel"
    data-testid="character-issues-panel"
    aria-label="人物一致性问题"
  >
    <CharacterIssuesHeader
      :loading="loading"
      :summary="summary"
      @scan="fetchIssues"
    />

    <CharacterIssuesStatus
      v-if="showStatus"
      :error="error"
      :loading="loading"
      :scanned="scanned"
      :chapter-count="chapterList.length"
    />
    <CharacterIssueList
      v-else
      :chapters="chapterList"
      :generating-draft="generatingDraft"
      @toggle-chapter="toggleChapter"
      @generate-draft="generateDraft"
    />

    <CharacterIssueDraftModal
      v-model="showDraftModal"
      :preview="draftPreview"
      :applying="applying"
      :apply-result="applyResult"
      @apply="applyDraft"
      @rollback="rollbackRevision"
    />
  </section>
</template>

<script setup>
import { computed, ref } from "vue";
import axios from "../utils/axios";
import {
  characterIssueApplyResultFromResponse,
  characterIssueDraftFromResponse,
  characterIssuesFromResponse,
  characterResponseData,
  issueDraftKey,
} from "../utils/characterIssuesView";
import CharacterIssueDraftModal from "./character-issues/CharacterIssueDraftModal.vue";
import CharacterIssueList from "./character-issues/CharacterIssueList.vue";
import CharacterIssuesHeader from "./character-issues/CharacterIssuesHeader.vue";
import CharacterIssuesStatus from "./character-issues/CharacterIssuesStatus.vue";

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

const showStatus = computed(
  () =>
    loading.value || error.value || !scanned.value || !chapterList.value.length,
);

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
      const issuesState = characterIssuesFromResponse(data);
      summary.value = issuesState.summary;
      chapterList.value = issuesState.chapters;
      scanned.value = true;
    }
  } catch (err) {
    error.value = "扫描失败: " + (err.response?.data?.detail || err.message);
  } finally {
    loading.value = false;
  }
}

function toggleChapter(chapter) {
  chapter._expanded = !chapter._expanded;
}

async function generateDraft(chapter, issue) {
  const key = issueDraftKey(chapter, issue);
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
      draftPreview.value = characterIssueDraftFromResponse(data);
      pendingApply.value = characterResponseData(data);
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
      applyResult.value = characterIssueApplyResultFromResponse(data);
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
</style>
