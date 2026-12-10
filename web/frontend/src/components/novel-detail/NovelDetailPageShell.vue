<template>
  <div>
    <div v-if="novel" class="novel-detail">
      <div class="breadcrumb">
        <router-link to="/novels">📚 小说管理</router-link>
        <span>/</span>
        <span>{{ novel.title }}</span>
      </div>

      <NovelDetailHeader
        :novel="novel"
        :chapter-count="chapters.length"
        :generating-chapter="generatingChapter"
        :exporting-novel="exportingNovel"
        :format-date="formatDate"
        @enter-editor="$emit('enter-editor')"
        @generate-next-chapter="$emit('generate-next-chapter')"
        @open-full-generator="$emit('update:showFullGenerator', true)"
        @edit-novel="$emit('edit-novel')"
        @delete-novel="$emit('delete-novel')"
        @export-novel="$emit('export-novel', $event)"
      />

      <NovelStatsRow
        :chapter-count="chapters.length"
        :character-count="characters.length"
        :total-words="totalWords"
        @scroll-to-section="$emit('scroll-to-section', $event)"
      />

      <NovelHealthPanel
        :health-data="healthData"
        :health-level="healthLevel"
        @refresh="$emit('refresh-health')"
      />

      <NovelDetailOperationsStack
        :novel-id="novelId"
        @open-chapter-number="$emit('open-chapter-number', $event)"
        @task-changed="$emit('reload-detail')"
        @open-generator="$emit('update:showFullGenerator', true)"
        @open-export="$emit('export-novel', 'txt')"
      />

      <NovelChapterOutlinePanel
        :active-tab="activeTab"
        :chapters="chapters"
        :displayed-chapters="displayedChapters"
        :chapter-display-count="chapterDisplayCount"
        :outlines="outlines"
        :format-date="formatDate"
        @update:active-tab="$emit('update:activeTab', $event)"
        @load-outlines="$emit('load-outlines')"
        @create-new-chapter="$emit('create-new-chapter')"
        @add-outline-row="$emit('add-outline-row')"
        @open-chapter="$emit('open-chapter', $event)"
        @edit-chapter="$emit('edit-chapter', $event)"
        @delete-chapter="$emit('delete-chapter', $event)"
        @load-more-chapters="$emit('load-more-chapters')"
        @update:outline-field="$emit('update:outlineField', $event)"
        @save-outline="$emit('save-outline', $event)"
        @delete-outline="$emit('delete-outline', $event)"
      />

      <NovelCharacterList :novel-id="novelId" :characters="characters" />

      <NovelForeshadowPanel
        :foreshadows="foreshadows"
        :urgent-foreshadows="urgentForeshadows"
        :show-dialog="showForeshadowDialog"
        :new-foreshadow="newForeshadow"
        :status-text="foreshadowStatusText"
        @open-dialog="$emit('update:showForeshadowDialog', true)"
        @close-dialog="$emit('update:showForeshadowDialog', false)"
        @refresh="$emit('refresh-foreshadows')"
        @resolve="$emit('resolve-foreshadow', $event)"
        @update:new-foreshadow-field="
          $emit('update:newForeshadowField', $event)
        "
        @create="$emit('create-foreshadow')"
      />
    </div>

    <div v-else class="loading-state">
      <div class="spinner"></div>
      <p>加载中...</p>
    </div>

    <FullNovelGenerator
      :novel-id="novelId"
      :visible="showFullGenerator"
      @close="$emit('update:showFullGenerator', false)"
      @success="$emit('reload-detail')"
    />
  </div>
</template>

<script setup>
import FullNovelGenerator from "../FullNovelGenerator.vue";
import { formatDate } from "../../utils/constants";
import NovelChapterOutlinePanel from "./NovelChapterOutlinePanel.vue";
import NovelCharacterList from "./NovelCharacterList.vue";
import NovelDetailHeader from "./NovelDetailHeader.vue";
import NovelDetailOperationsStack from "./NovelDetailOperationsStack.vue";
import NovelForeshadowPanel from "./NovelForeshadowPanel.vue";
import NovelHealthPanel from "./NovelHealthPanel.vue";
import NovelStatsRow from "./NovelStatsRow.vue";

defineProps({
  activeTab: {
    type: String,
    required: true,
  },
  chapterDisplayCount: {
    type: Number,
    required: true,
  },
  chapters: {
    type: Array,
    default: () => [],
  },
  characters: {
    type: Array,
    default: () => [],
  },
  displayedChapters: {
    type: Array,
    default: () => [],
  },
  exportingNovel: {
    type: Boolean,
    default: false,
  },
  foreshadowStatusText: {
    type: String,
    default: "",
  },
  foreshadows: {
    type: Array,
    default: () => [],
  },
  generatingChapter: {
    type: Boolean,
    default: false,
  },
  healthData: {
    type: Object,
    default: null,
  },
  healthLevel: {
    type: String,
    default: "",
  },
  newForeshadow: {
    type: Object,
    required: true,
  },
  novel: {
    type: Object,
    default: null,
  },
  novelId: {
    type: [Number, String],
    required: true,
  },
  outlines: {
    type: Array,
    default: () => [],
  },
  showForeshadowDialog: {
    type: Boolean,
    default: false,
  },
  showFullGenerator: {
    type: Boolean,
    default: false,
  },
  totalWords: {
    type: Number,
    default: 0,
  },
  urgentForeshadows: {
    type: Array,
    default: () => [],
  },
});

defineEmits([
  "add-outline-row",
  "create-foreshadow",
  "create-new-chapter",
  "delete-chapter",
  "delete-novel",
  "delete-outline",
  "edit-chapter",
  "edit-novel",
  "enter-editor",
  "export-novel",
  "generate-next-chapter",
  "load-more-chapters",
  "load-outlines",
  "open-chapter",
  "open-chapter-number",
  "refresh-foreshadows",
  "refresh-health",
  "reload-detail",
  "resolve-foreshadow",
  "save-outline",
  "scroll-to-section",
  "update:activeTab",
  "update:newForeshadowField",
  "update:outlineField",
  "update:showForeshadowDialog",
  "update:showFullGenerator",
]);
</script>

<style scoped>
.novel-detail {
  animation: slideUp 0.5s ease-in;
}

.breadcrumb {
  margin-bottom: 20px;
  color: var(--ink-light);
  font-size: 14px;
}

.breadcrumb a {
  color: var(--cinnabar);
  text-decoration: none;
}

.breadcrumb a:hover {
  text-decoration: underline;
}

.breadcrumb span {
  margin: 0 8px;
  color: var(--ink-medium);
}

.loading-state {
  text-align: center;
  padding: 60px;
}

.spinner {
  width: 40px;
  height: 40px;
  border: 3px solid var(--border-cinnabar);
  border-top-color: var(--cinnabar);
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
  margin: 0 auto 20px;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}
</style>
