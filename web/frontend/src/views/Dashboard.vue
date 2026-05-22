<template>
  <div class="dashboard">
    <div class="dash-hero">
      <div class="hero-bg"></div>
      <div class="hero-content">
        <div class="hero-ornament-left">❋ ❋ ❋</div>
        <h1 class="hero-title gold-text">墨 韵 阁</h1>
        <div class="hero-ornament-right">❋ ❋ ❋</div>
      </div>
      <p class="hero-subtitle">AI驱动的网文创作平台 · 以墨为骨，以韵为魂</p>
      <div class="hero-divider">
        <span class="hd-line"></span>
        <span class="hd-diamond">◆</span>
        <span class="hd-diamond-sm">◇</span>
        <span class="hd-diamond">◆</span>
        <span class="hd-line"></span>
      </div>
    </div>

    <div class="quick-actions">
      <button class="action-card" @click="$router.push('/novels')">
        <div class="action-icon-wrap">
          <span class="action-icon">📚</span>
        </div>
        <span class="action-label">创建书卷</span>
        <span class="action-desc">开卷有益</span>
      </button>
      <button class="action-card accent" @click="showQuickGenerate = true">
        <div class="action-icon-wrap">
          <span class="action-icon">🚀</span>
        </div>
        <span class="action-label">一键成书</span>
        <span class="action-desc">落笔生花</span>
      </button>
      <button class="action-card" @click="$router.push('/batches')">
        <div class="action-icon-wrap">
          <span class="action-icon">📦</span>
        </div>
        <span class="action-label">批量生成</span>
        <span class="action-desc">多卷齐发</span>
      </button>
      <button class="action-card" @click="$router.push('/references')">
        <div class="action-icon-wrap">
          <span class="action-icon">📖</span>
        </div>
        <span class="action-label">典籍库</span>
        <span class="action-desc">博古通今</span>
      </button>
      <button class="action-card" @click="$router.push('/custom-api')">
        <div class="action-icon-wrap">
          <span class="action-icon">⚙️</span>
        </div>
        <span class="action-label">机关术</span>
        <span class="action-desc">巧夺天工</span>
      </button>
      <button
        class="action-card"
        aria-label="导入示例"
        @click="previewExampleData"
      >
        <div class="action-icon-wrap">
          <span class="action-icon">📦</span>
        </div>
        <span class="action-label">示例数据</span>
        <span class="action-desc">快速体验</span>
      </button>
    </div>

    <ProductWorkspace
      :novels="workspaceNovels"
      @open-novel="openNovel"
      @open-editor="openEditor"
      @start-generation="startGenerate"
      @open-readiness="openNovelReadiness"
      @open-narrative="openNovelNarrative"
      @open-tasks="openNovelTasks"
      @open-export="openNovel"
      @open-references="openReferences"
    />

    <div class="stats-row">
      <div
        class="stat-card gothic-card clickable"
        :class="{ expanded: showWordsDetail }"
        @click="showWordsDetail = !showWordsDetail"
      >
        <div class="stat-ornament">◈</div>
        <div class="stat-icon">✍️</div>
        <div class="stat-value gold-text">{{ stats.totalWords }}</div>
        <div class="stat-label">
          总字数
          <span class="expand-hint">{{ showWordsDetail ? "▲" : "▼" }}</span>
        </div>

        <transition name="slide">
          <div v-if="showWordsDetail" class="words-detail" @click.stop>
            <div v-if="novelWordDetails.length === 0" class="words-empty">
              暂无作品
            </div>
            <div
              v-for="nw in novelWordDetails"
              :key="nw.id"
              class="novel-word-card"
              @click="openNovel(nw.id)"
            >
              <div class="nwc-header">
                <span class="nwc-title">{{ nw.title }}</span>
                <span class="nwc-genre">{{ nw.genre || "未分类" }}</span>
              </div>
              <div class="nwc-total">
                <span>{{ nw.chapter_count }} 章</span>
                <span class="nwc-total-words"
                  >{{ nw.total_words.toLocaleString() }} 字</span
                >
              </div>
            </div>
          </div>
        </transition>
      </div>
    </div>

    <div class="two-col">
      <div class="section gothic-card">
        <div class="section-header">
          <h3 class="cinnabar-text">📝 最近创作</h3>
          <router-link to="/novels" class="link-more">查看全部 →</router-link>
        </div>
        <div
          v-if="recentNovels.length === 0 && !novelStore.loading"
          class="empty-hint"
        >
          还没有小说，<router-link to="/novels">点击创建</router-link>
        </div>
        <div v-else-if="novelStore.loading" class="skeleton-list">
          <div v-for="i in 3" :key="i" class="skeleton-item">
            <div class="skeleton-line skeleton-line-title"></div>
            <div class="skeleton-line skeleton-line-short"></div>
          </div>
        </div>
        <div v-else class="novel-list">
          <div v-for="novel in recentNovels" :key="novel.id" class="novel-item">
            <div class="novel-item-info" @click="openNovel(novel.id)">
              <h4>{{ novel.title }}</h4>
              <div class="novel-item-meta">
                <span class="imperial-badge">{{
                  novel.genre || "未分类"
                }}</span>
                <span v-if="novel.chapter_count" class="gold-badge"
                  >📜 {{ novel.chapter_count }}章</span
                >
                <span v-if="novel.total_words" class="gold-badge"
                  >✍️ {{ novel.total_words }}字</span
                >
              </div>
            </div>
            <div class="novel-item-actions">
              <button
                class="quick-edit-btn"
                title="继续编辑"
                @click.stop="openEditor(novel.id)"
              >
                ✍️
              </button>
              <span class="novel-item-arrow" @click="openNovel(novel.id)"
                >→</span
              >
            </div>
          </div>
        </div>
      </div>

      <div class="section gothic-card">
        <div class="section-header">
          <h3 class="cinnabar-text">📖 参考作品</h3>
          <router-link to="/references" class="link-more"
            >查看全部 →</router-link
          >
        </div>
        <div v-if="recentRefs.length === 0" class="empty-hint">
          还没有参考，<router-link to="/references">点击上传</router-link>
        </div>
        <div v-else class="ref-list">
          <div
            v-for="ref in recentRefs"
            :key="ref.id"
            class="ref-item"
            @click="$router.push('/references')"
          >
            <div class="ref-item-info">
              <h4>{{ ref.title }}</h4>
              <span class="ref-meta"
                >{{ ref.author || "匿名" }} ·
                {{
                  ref.word_count
                    ? (ref.word_count / 10000).toFixed(1) + "万字"
                    : ""
                }}</span
              >
            </div>
            <span class="ref-item-arrow">→</span>
          </div>
        </div>
      </div>
    </div>

    <div
      v-if="showQuickGenerate"
      class="modal-overlay"
      @click.self="showQuickGenerate = false"
      @keydown.escape="showQuickGenerate = false"
    >
      <div
        class="modal-content gothic-card"
        role="dialog"
        aria-modal="true"
        aria-label="一键生成全书"
      >
        <h3 class="cinnabar-text" style="margin-bottom: 16px">
          🚀 一键生成全书
        </h3>

        <div v-if="quickGenStep === 'select'" class="step-select">
          <div class="create-new-btn" @click="quickGenStep = 'create'">
            <span class="create-icon">✨</span>
            <span class="create-text">创建新书卷并生成</span>
            <span class="create-arrow">→</span>
          </div>

          <div v-if="recentNovels.length > 0" class="select-divider">
            <span class="sd-line"></span>
            <span class="sd-text">或选择已有书卷</span>
            <span class="sd-line"></span>
          </div>

          <div v-if="recentNovels.length > 0" class="novel-select-list">
            <div
              v-for="novel in recentNovels"
              :key="novel.id"
              class="novel-select-item"
              @click="startGenerate(novel.id)"
            >
              <span>📚 {{ novel.title }}</span>
              <span style="color: var(--ink-light); font-size: 12px">{{
                novel.genre || "未分类"
              }}</span>
            </div>
          </div>
        </div>

        <div v-if="quickGenStep === 'create'" class="step-create">
          <div class="form-group">
            <label>书卷标题</label>
            <input
              v-model="quickNovel.title"
              class="input-gothic"
              placeholder="输入小说标题"
            />
          </div>
          <div class="form-group">
            <label>作者</label>
            <input
              v-model="quickNovel.author"
              class="input-gothic"
              placeholder="输入作者名（可选）"
            />
          </div>
          <div class="form-group">
            <label>类型</label>
            <div class="quick-genres">
              <span
                v-for="genre in presetGenres"
                :key="genre"
                :class="[
                  'quick-genre-tag',
                  { selected: quickNovel.genres.includes(genre) },
                ]"
                @click="toggleQuickGenre(genre)"
                >{{ genre }}</span
              >
            </div>
          </div>
          <div class="modal-actions">
            <button class="btn-gothic" @click="quickGenStep = 'select'">
              返回
            </button>
            <button
              class="btn-gothic btn-primary"
              :disabled="!quickNovel.title.trim()"
              @click="createAndGenerate"
            >
              🚀 创建并生成
            </button>
          </div>
        </div>

        <div v-if="quickGenStep === 'select'" class="modal-actions">
          <button class="btn-gothic" @click="showQuickGenerate = false">
            关闭
          </button>
        </div>
      </div>
    </div>

    <FullNovelGenerator
      v-if="generateNovelId"
      :novel-id="generateNovelId"
      :visible="!!generateNovelId"
      @close="generateNovelId = null"
      @success="onGenerateSuccess"
    />

    <div
      v-if="showExamplePreview"
      class="modal-overlay"
      @click.self="showExamplePreview = false"
    >
      <div
        class="modal-content gothic-card"
        role="dialog"
        style="max-width: 600px"
      >
        <h3 class="cinnabar-text" style="margin-bottom: 16px">
          📦 示例数据预览
        </h3>
        <div
          v-if="examplePreview?.novels"
          style="max-height: 400px; overflow-y: auto"
        >
          <div
            v-for="n in examplePreview.novels"
            :key="n.title"
            class="gothic-card"
            style="padding: 12px; margin-bottom: 8px"
          >
            <div style="font-weight: bold; color: var(--gold-accent)">
              {{ n.title }}
            </div>
            <div
              style="font-size: 12px; color: var(--ink-light); margin-top: 4px"
            >
              题材: {{ n.genre }} | 目标: {{ n.target_chapters }}章
            </div>
            <div
              style="font-size: 12px; color: var(--ink-light); margin-top: 2px"
            >
              {{ n.description }}
            </div>
          </div>
        </div>
        <div class="modal-actions" style="margin-top: 16px">
          <button
            class="btn-gothic"
            @click="
              importExampleData();
              showExamplePreview = false;
            "
          >
            确认导入
          </button>
          <button
            class="btn-gothic"
            style="border-color: var(--ink-medium)"
            @click="showExamplePreview = false"
          >
            取消
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from "vue";
import { useRouter } from "vue-router";
import { useNovelStore } from "../stores/novel";
import { useReferenceStore } from "../stores/reference";
import { usePresetStore } from "../stores/preset";
import FullNovelGenerator from "../components/FullNovelGenerator.vue";
import ProductWorkspace from "../components/ProductWorkspace.vue";
import { GENRE_LIST } from "../utils/constants";
import axios from "../utils/axios";

import { showToast } from "../utils/toast";
import { useConfirm } from "../composables/useConfirm";
const router = useRouter();
const novelStore = useNovelStore();
const referenceStore = useReferenceStore();
const presetStore = usePresetStore();
const { confirm } = useConfirm();

const stats = ref({ totalWords: 0 });
const recentNovels = ref([]);
const recentRefs = ref([]);
const showQuickGenerate = ref(false);
const generateNovelId = ref(null);
const quickGenStep = ref("select");
const quickNovel = ref({ title: "", author: "", genres: [] });
const showWordsDetail = ref(false);
const novelWordDetails = ref([]);

const presetGenres = computed(() => {
  const genres = presetStore.genres;
  if (genres && Object.keys(genres).length > 0) {
    return Object.keys(genres);
  }
  return GENRE_LIST.map((g) => g.label);
});

const workspaceNovels = computed(() =>
  recentNovels.value.map((novel) => {
    const stats = novelWordDetails.value.find((item) => item.id === novel.id);
    return {
      ...novel,
      chapter_count: stats?.chapter_count ?? novel.chapter_count ?? 0,
      total_words: stats?.total_words ?? novel.total_words ?? 0,
    };
  }),
);

onMounted(() => {
  loadDashboard();
});

async function loadDashboard() {
  try {
    const [, , statsRes] = await Promise.all([
      novelStore.fetchNovels(),
      referenceStore.fetchReferences(),
      axios.get("/novels/stats/summary"),
    ]);

    const refs = referenceStore.references;
    const novelStats =
      (statsRes && statsRes.data && (statsRes.data.data || statsRes.data)) ||
      [];

    recentNovels.value = novelStore.novels.slice(0, 5);
    recentRefs.value = refs.slice(0, 5);

    let totalWords = 0;
    const details = [];

    for (const ns of novelStats) {
      totalWords += ns.total_words || 0;
      details.push({
        id: ns.id,
        title: ns.title,
        genre: ns.genre,
        chapter_count: ns.chapter_count || 0,
        total_words: ns.total_words || 0,
      });

      const novel = novelStore.novels.find((n) => n.id === ns.id);
      if (novel) {
        novel.chapter_count = ns.chapter_count || 0;
        novel.total_words = ns.total_words || 0;
      }
    }

    novelWordDetails.value = details;
    stats.value = {
      totalWords:
        totalWords > 10000
          ? (totalWords / 10000).toFixed(1) + "万"
          : totalWords.toLocaleString(),
    };
  } catch (error) {
    console.error("加载仪表盘失败:", error);
    showToast("加载仪表盘失败，请刷新重试", "error");
  }
}

function openNovel(novelId) {
  router.push(`/novels/${novelId}`);
}

function openNovelTasks(novelId) {
  router.push({ path: `/novels/${novelId}`, hash: "#section-tasks" });
}

function openNovelReadiness(novelId) {
  router.push({ path: `/novels/${novelId}`, hash: "#section-readiness" });
}

function openNovelNarrative(novelId) {
  router.push({ path: `/novels/${novelId}`, hash: "#section-narrative" });
}

function openReferences() {
  router.push({ path: "/references", query: { open: "diagnostics" } });
}

function openEditor(novelId) {
  router.push({ path: "/editor", query: { novel_id: novelId } });
}

function startGenerate(novelId) {
  showQuickGenerate.value = false;
  generateNovelId.value = novelId;
}

function toggleQuickGenre(genre) {
  const idx = quickNovel.value.genres.indexOf(genre);
  if (idx >= 0) {
    quickNovel.value.genres.splice(idx, 1);
  } else {
    quickNovel.value.genres.push(genre);
  }
}

const examplePreview = ref(null);
const showExamplePreview = ref(false);

async function previewExampleData() {
  try {
    const res = await axios.get("/examples/preview");
    if (res.data.success) {
      examplePreview.value = res.data.data;
      showExamplePreview.value = true;
    }
  } catch (error) {
    showToast("预览失败", "error");
  }
}

async function importExampleData() {
  const ok = await confirm(
    "确定要导入示例小说数据吗？这将创建一部示例小说用于体验功能。",
    { title: "导入示例数据" },
  );
  if (!ok) return;
  try {
    const res = await axios.post("/examples/import");
    const data = res.data.data || res.data;
    if (res.data.success) {
      showToast(
        `示例数据导入成功！创建了 ${data.count || 1} 部小说`,
        "success",
      );
      await loadDashboard();
    }
  } catch (error) {
    showToast(
      "导入失败: " + (error.response?.data?.detail || "未知错误"),
      "error",
    );
  }
}

async function createAndGenerate() {
  if (!quickNovel.value.title.trim()) return;

  try {
    const res = await novelStore.createNovel({
      title: quickNovel.value.title.trim(),
      author: quickNovel.value.author.trim() || "匿名",
      genre: quickNovel.value.genres.join(","),
      description: "",
    });

    const novelId =
      res?.data?.novel_id || res?.data?.id || res?.novel_id || res?.id;
    if (!novelId) {
      showToast("小说创建成功但未获取到ID，请手动选择", "warning");
      showQuickGenerate.value = false;
      quickGenStep.value = "select";
      loadDashboard();
      return;
    }

    showQuickGenerate.value = false;
    quickNovel.value = { title: "", author: "", genres: [] };
    quickGenStep.value = "select";
    generateNovelId.value = novelId;
    loadDashboard();
  } catch (error) {
    console.error("创建小说失败:", error);
    const msg = error.response?.data?.detail || error.message || "未知错误";
    showToast("创建失败: " + msg, "error");
  }
}

function onGenerateSuccess() {
  generateNovelId.value = null;
  loadDashboard();
}
</script>

<style scoped>
.dashboard {
  animation: fadeInUp 0.6s ease-in;
}

.dash-hero {
  position: relative;
  text-align: center;
  padding: 40px 20px 30px;
  margin-bottom: 24px;
  overflow: hidden;
  border-radius: 8px;
  border: 1px solid var(--border-gold);
  background: linear-gradient(160deg, var(--bg-secondary), var(--bg-tertiary));
}

.hero-bg {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background:
    radial-gradient(
      ellipse at 20% 50%,
      rgba(212, 168, 67, 0.08) 0%,
      transparent 50%
    ),
    radial-gradient(
      ellipse at 80% 50%,
      rgba(194, 58, 43, 0.06) 0%,
      transparent 50%
    ),
    radial-gradient(
      ellipse at 50% 0%,
      rgba(212, 168, 67, 0.05) 0%,
      transparent 60%
    );
  pointer-events: none;
}

.dash-hero::before {
  content: "";
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 3px;
  background: linear-gradient(
    90deg,
    transparent,
    var(--gold-dark),
    var(--gold-accent),
    var(--gold-shimmer),
    var(--gold-accent),
    var(--gold-dark),
    transparent
  );
}

.dash-hero::after {
  content: "";
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  height: 2px;
  background: linear-gradient(
    90deg,
    transparent,
    var(--cinnabar-dark),
    var(--cinnabar),
    var(--cinnabar-dark),
    transparent
  );
  opacity: 0.5;
}

.hero-content {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 20px;
  position: relative;
  z-index: 1;
}

.hero-title {
  font-size: 48px;
  font-weight: 900;
  letter-spacing: 16px;
  margin: 0;
  position: relative;
}

.hero-ornament-left,
.hero-ornament-right {
  color: var(--gold-dark);
  font-size: 10px;
  letter-spacing: 4px;
  opacity: 0.4;
}

.hero-subtitle {
  color: var(--ink-light);
  font-size: 14px;
  margin: 12px 0 0;
  letter-spacing: 3px;
  position: relative;
  z-index: 1;
}

.hero-divider {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  margin-top: 16px;
  position: relative;
  z-index: 1;
}

.hd-line {
  width: 60px;
  height: 1px;
  background: linear-gradient(90deg, transparent, var(--border-gold));
}

.hd-line:last-child {
  background: linear-gradient(90deg, var(--border-gold), transparent);
}

.hd-diamond {
  color: var(--gold-accent);
  font-size: 10px;
  text-shadow: 0 0 8px rgba(212, 168, 67, 0.4);
}

.hd-diamond-sm {
  color: var(--gold-dark);
  font-size: 8px;
}

.quick-actions {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: 16px;
  margin-bottom: 24px;
}

.action-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  padding: 24px 12px 18px;
  background: linear-gradient(160deg, var(--bg-secondary), var(--bg-tertiary));
  border: 1px solid var(--border-gold);
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.4s cubic-bezier(0.25, 0.46, 0.45, 0.94);
  color: var(--paper-white);
  position: relative;
  overflow: hidden;
}

.action-card::before {
  content: "";
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 2px;
  background: linear-gradient(
    90deg,
    transparent,
    var(--gold-dark),
    var(--gold-accent),
    var(--gold-dark),
    transparent
  );
  opacity: 0.4;
}

.action-card::after {
  content: "";
  position: absolute;
  top: -50%;
  left: -50%;
  width: 200%;
  height: 200%;
  background: radial-gradient(
    circle,
    rgba(212, 168, 67, 0.06) 0%,
    transparent 60%
  );
  opacity: 0;
  transition: opacity 0.4s;
}

.action-card:hover {
  border-color: var(--gold-accent);
  transform: translateY(-4px);
  box-shadow:
    0 8px 32px rgba(0, 0, 0, 0.4),
    0 0 2px var(--gold-accent),
    0 0 20px rgba(212, 168, 67, 0.1);
}

.action-card:hover::after {
  opacity: 1;
}

.action-card.accent {
  border-color: var(--cinnabar-dark);
  background: linear-gradient(
    160deg,
    rgba(194, 58, 43, 0.08),
    var(--bg-tertiary)
  );
}

.action-card.accent::before {
  background: linear-gradient(
    90deg,
    transparent,
    var(--cinnabar-dark),
    var(--cinnabar),
    var(--cinnabar-dark),
    transparent
  );
  opacity: 0.6;
}

.action-card.accent:hover {
  border-color: var(--cinnabar);
  box-shadow:
    0 8px 32px rgba(0, 0, 0, 0.4),
    0 0 2px var(--cinnabar),
    0 0 20px rgba(194, 58, 43, 0.15);
}

.action-icon-wrap {
  width: 48px;
  height: 48px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  background: rgba(212, 168, 67, 0.08);
  border: 1px solid var(--border-gold);
  position: relative;
  z-index: 1;
}

.action-card.accent .action-icon-wrap {
  background: rgba(194, 58, 43, 0.1);
  border-color: var(--cinnabar-dark);
}

.action-icon {
  font-size: 24px;
}

.action-label {
  font-size: 15px;
  font-weight: 700;
  letter-spacing: 2px;
  position: relative;
  z-index: 1;
  color: var(--gold-light);
}

.action-card.accent .action-label {
  color: var(--cinnabar-light);
}

.action-desc {
  font-size: 11px;
  color: var(--ink-light);
  letter-spacing: 2px;
  position: relative;
  z-index: 1;
}

.stats-row {
  display: grid;
  grid-template-columns: 1fr;
  gap: 16px;
  margin-bottom: 24px;
}

.stat-card {
  text-align: center;
  padding: 20px 12px;
  position: relative;
}

.stat-card.clickable {
  cursor: pointer;
  transition: all 0.3s;
}

.stat-card.clickable:hover {
  border-color: var(--gold-accent);
  box-shadow: 0 0 12px rgba(212, 168, 67, 0.1);
}

.stat-card.expanded {
  border-color: var(--gold-accent);
}

.expand-hint {
  font-size: 10px;
  color: var(--ink-light);
  margin-left: 4px;
}

.words-detail {
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid var(--border-ink);
  text-align: left;
  max-height: 500px;
  overflow-y: auto;
}

.words-empty {
  text-align: center;
  padding: 20px;
  color: var(--ink-light);
  font-size: 13px;
}

.novel-word-card {
  background: rgba(0, 0, 0, 0.3);
  border: 1px solid var(--border-ink);
  border-radius: 6px;
  padding: 14px 16px;
  margin-bottom: 10px;
  cursor: pointer;
  transition: all 0.3s;
}

.novel-word-card:hover {
  border-color: var(--border-gold);
  background: rgba(212, 168, 67, 0.04);
}

.nwc-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
}

.nwc-title {
  font-size: 15px;
  font-weight: 700;
  color: var(--paper-white);
  letter-spacing: 1px;
}

.nwc-genre {
  font-size: 11px;
  color: var(--ink-light);
  background: rgba(212, 168, 67, 0.1);
  padding: 2px 8px;
  border-radius: 3px;
  border: 1px solid var(--border-gold);
}

.nwc-total {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-top: 8px;
  border-top: 1px solid var(--border-ink);
  font-size: 12px;
  color: var(--ink-light);
}

.nwc-total-words {
  color: var(--gold-accent);
  font-weight: 700;
  font-size: 14px;
}

.slide-enter-active,
.slide-leave-active {
  transition: all 0.3s ease;
  max-height: 500px;
  overflow: hidden;
}

.slide-enter-from,
.slide-leave-to {
  max-height: 0;
  opacity: 0;
  padding-top: 0;
  margin-top: 0;
}

.stat-ornament {
  position: absolute;
  top: 6px;
  right: 8px;
  color: var(--gold-dark);
  font-size: 8px;
  opacity: 0.3;
}

.stat-icon {
  font-size: 28px;
  margin-bottom: 8px;
}

.stat-value {
  font-size: 28px;
  font-weight: 900;
  margin-bottom: 4px;
}

.stat-label {
  font-size: 12px;
  color: var(--ink-light);
  letter-spacing: 2px;
}

.two-col {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
}

.section {
  padding: 20px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--border-ink);
}

.section-header h3 {
  margin: 0;
  font-size: 16px;
  letter-spacing: 2px;
}

.link-more {
  color: var(--ink-light);
  font-size: 12px;
  text-decoration: none;
  letter-spacing: 1px;
  transition: color 0.2s;
}

.link-more:hover {
  color: var(--gold-accent);
}

.empty-hint {
  text-align: center;
  padding: 30px;
  color: var(--ink-light);
  font-size: 13px;
  letter-spacing: 1px;
}

.empty-hint a {
  color: var(--gold-accent);
  text-decoration: none;
}

.skeleton-list {
  padding: 10px 0;
}

.skeleton-item {
  padding: 12px 0;
  border-bottom: 1px solid var(--border-subtle);
}

.skeleton-line {
  background: linear-gradient(
    90deg,
    var(--border-subtle) 25%,
    var(--bg-secondary) 50%,
    var(--border-subtle) 75%
  );
  background-size: 200% 100%;
  animation: skeleton-shimmer 1.5s infinite;
  border-radius: 4px;
  height: 16px;
  margin-bottom: 8px;
}

.skeleton-line-title {
  width: 60%;
  height: 20px;
}

.skeleton-line-short {
  width: 40%;
  height: 12px;
}

@keyframes skeleton-shimmer {
  0% {
    background-position: 200% 0;
  }
  100% {
    background-position: -200% 0;
  }
}

.novel-list,
.ref-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.novel-item,
.ref-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 14px;
  background: rgba(0, 0, 0, 0.25);
  border: 1px solid transparent;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.3s;
}

.novel-item:hover,
.ref-item:hover {
  border-color: var(--border-gold);
  background: rgba(212, 168, 67, 0.04);
  box-shadow: inset 0 0 12px rgba(212, 168, 67, 0.03);
}

.novel-item h4,
.ref-item h4 {
  margin: 0 0 6px;
  color: var(--paper-white);
  font-size: 14px;
  letter-spacing: 1px;
}

.novel-item-meta,
.ref-meta {
  display: flex;
  gap: 6px;
  font-size: 12px;
  color: var(--ink-light);
  flex-wrap: wrap;
}

.novel-item-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.quick-edit-btn {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: rgba(212, 168, 67, 0.08);
  border: 1px solid var(--border-gold);
  color: var(--gold-accent);
  font-size: 14px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.3s;
  opacity: 0;
  transform: scale(0.8);
}

.novel-item:hover .quick-edit-btn {
  opacity: 1;
  transform: scale(1);
}

.quick-edit-btn:hover {
  background: rgba(212, 168, 67, 0.2);
  box-shadow: 0 2px 8px rgba(212, 168, 67, 0.15);
}

.novel-item-arrow,
.ref-item-arrow {
  color: var(--ink-medium);
  font-size: 16px;
  transition: all 0.3s;
}

.novel-item:hover .novel-item-arrow,
.ref-item:hover .ref-item-arrow {
  color: var(--gold-accent);
  transform: translateX(3px);
}

.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.88);
  backdrop-filter: blur(8px);
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 1000;
}

.modal-content {
  max-width: 500px;
  width: 90%;
  padding: 28px;
}

.novel-select-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  max-height: 300px;
  overflow-y: auto;
}

.novel-select-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 14px 18px;
  background: rgba(0, 0, 0, 0.3);
  border: 1px solid var(--border-ink);
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.3s;
  color: var(--paper-white);
}

.novel-select-item:hover {
  border-color: var(--border-gold);
  background: rgba(212, 168, 67, 0.06);
}

.modal-actions {
  display: flex;
  gap: 12px;
  justify-content: flex-end;
  margin-top: 24px;
}

.create-new-btn {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px 20px;
  background: linear-gradient(
    135deg,
    rgba(194, 58, 43, 0.12),
    rgba(194, 58, 43, 0.04)
  );
  border: 1px solid var(--cinnabar-dark);
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.3s;
  margin-bottom: 16px;
}

.create-new-btn:hover {
  border-color: var(--cinnabar);
  background: linear-gradient(
    135deg,
    rgba(194, 58, 43, 0.2),
    rgba(194, 58, 43, 0.08)
  );
  box-shadow: 0 4px 16px rgba(194, 58, 43, 0.15);
  transform: translateY(-2px);
}

.create-icon {
  font-size: 24px;
}

.create-text {
  flex: 1;
  color: var(--cinnabar-light);
  font-size: 15px;
  font-weight: 600;
  letter-spacing: 2px;
}

.create-arrow {
  color: var(--cinnabar);
  font-size: 18px;
  transition: transform 0.3s;
}

.create-new-btn:hover .create-arrow {
  transform: translateX(4px);
}

.select-divider {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 12px 0;
}

.sd-line {
  flex: 1;
  height: 1px;
  background: var(--border-ink);
}

.sd-text {
  color: var(--ink-medium);
  font-size: 12px;
  letter-spacing: 1px;
  white-space: nowrap;
}

.form-group {
  margin-bottom: 16px;
}

.form-group label {
  display: block;
  color: var(--ink-light);
  margin-bottom: 6px;
  font-size: 13px;
  letter-spacing: 1px;
}

.quick-genres {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.quick-genre-tag {
  padding: 5px 12px;
  background: var(--bg-tertiary);
  border: 1px solid var(--border-ink);
  border-radius: 4px;
  font-size: 12px;
  color: var(--ink-light);
  cursor: pointer;
  transition: all 0.2s;
  user-select: none;
}

.quick-genre-tag:hover {
  border-color: var(--cinnabar);
  color: var(--paper-white);
}

.quick-genre-tag.selected {
  background: var(--cinnabar-dark);
  border-color: var(--cinnabar);
  color: var(--paper-light);
}

.btn-primary {
  background: linear-gradient(135deg, var(--cinnabar-dark), var(--cinnabar));
  border-color: var(--cinnabar);
}

.btn-primary:hover:not(:disabled) {
  background: var(--cinnabar);
  box-shadow: 0 4px 16px rgba(194, 58, 43, 0.3);
}

@media (max-width: 768px) {
  .quick-actions,
  .stats-row {
    grid-template-columns: repeat(2, 1fr);
  }
  .two-col {
    grid-template-columns: 1fr;
  }
  .hero-title {
    font-size: 32px;
    letter-spacing: 8px;
  }
  .hero-ornament-left,
  .hero-ornament-right {
    display: none;
  }
}
</style>
