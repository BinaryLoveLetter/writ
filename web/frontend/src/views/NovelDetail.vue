<template>
  <div>
    <div v-if="novel" class="novel-detail">
      <!-- 面包屑导航 -->
      <div class="breadcrumb">
        <router-link to="/novels">📚 小说管理</router-link>
        <span>/</span>
        <span>{{ novel.title }}</span>
      </div>

      <!-- 小说基本信息 -->
      <div class="novel-header gothic-card">
        <div class="novel-cover">
          <div class="cover-placeholder">💀</div>
        </div>

        <div class="novel-info">
          <h1 class="title-gothic" data-testid="novel-detail-title">
            {{ novel.title }}
          </h1>
          <div class="meta-tags">
            <!-- 显示多类型 -->
            <template v-if="novel.genreArray && novel.genreArray.length > 0">
              <span
                v-for="(genre, idx) in novel.genreArray"
                :key="idx"
                class="tag genre"
                >{{ genre }}</span
              >
            </template>
            <span v-else class="tag genre">{{ novel.genre || "未分类" }}</span>
            <span class="tag author">作者: {{ novel.author || "未设置" }}</span>
            <span class="tag date"
              >创建: {{ formatDate(novel.created_at) }}</span
            >
          </div>

          <p class="description">{{ novel.description || "暂无描述" }}</p>

          <div class="action-buttons">
            <button
              class="btn-gothic btn-primary"
              data-testid="enter-editor"
              aria-label="进入编辑器"
              @click="enterEditor"
            >
              ✍️ 进入编辑器
            </button>
            <button
              class="btn-gothic"
              data-testid="generate-next-chapter"
              :disabled="generatingChapter"
              aria-label="生成下一章"
              @click="generateNextChapter"
            >
              {{
                generatingChapter
                  ? `⏳ 正在生成第${(chapters.length || 0) + 1}章...`
                  : "🤖 生成下一章"
              }}
            </button>
            <div v-if="generatingChapter" class="generating-hint">
              AI写作中，预计需要30秒-2分钟，请耐心等待
            </div>
            <button
              class="btn-gothic btn-accent"
              data-testid="open-full-generator"
              aria-label="一键生成全书"
              @click="showFullGenerator = true"
            >
              🚀 一键生成全书
            </button>
            <button
              class="btn-gothic btn-small"
              aria-label="编辑小说"
              @click="editNovel"
            >
              ✏️ 编辑
            </button>
            <button
              class="btn-gothic btn-small btn-danger"
              aria-label="删除小说"
              @click="deleteNovel"
            >
              🗑️ 删除
            </button>
            <button
              class="btn-gothic btn-small"
              data-testid="export-txt"
              :disabled="exportingNovel"
              aria-label="导出TXT"
              @click="exportNovel('txt')"
            >
              📄 导出TXT
            </button>
            <button
              class="btn-gothic btn-small"
              :disabled="exportingNovel"
              aria-label="导出Markdown"
              @click="exportNovel('markdown')"
            >
              📑 导出MD
            </button>
          </div>
        </div>
      </div>

      <!-- 统计信息 -->
      <div class="stats-row">
        <div
          class="stat-box gothic-card clickable"
          @click="scrollToSection('chapters')"
        >
          <div class="stat-icon">📝</div>
          <div class="stat-value">{{ chapters.length }}</div>
          <div class="stat-label">章节数 ↓</div>
        </div>

        <div
          class="stat-box gothic-card clickable"
          @click="scrollToSection('characters')"
        >
          <div class="stat-icon">👥</div>
          <div class="stat-value">{{ characters.length }}</div>
          <div class="stat-label">角色数 ↓</div>
        </div>

        <div class="stat-box gothic-card">
          <div class="stat-icon">✍️</div>
          <div class="stat-value">{{ totalWords }}</div>
          <div class="stat-label">总字数</div>
        </div>
      </div>

      <div v-if="healthData" class="health-panel gothic-card">
        <div class="section-header">
          <h3>🩺 小说健康度</h3>
          <button
            class="btn-gothic btn-small"
            aria-label="刷新健康度"
            @click="loadHealthData"
          >
            🔄 刷新
          </button>
        </div>
        <div class="health-overview">
          <div class="health-score" :class="healthLevel">
            <span class="score-number">{{
              healthData.overall_health ?? 0
            }}</span>
            <span class="score-label">/ 100</span>
          </div>
          <div class="health-dimensions">
            <div class="dim-item">
              <span class="dim-label">📊 进度</span>
              <span class="dim-value"
                >{{ healthData.progress?.progress_pct ?? 0 }}%</span
              >
              <span class="dim-detail"
                >{{ healthData.progress?.written_chapters ?? 0 }}/{{
                  healthData.progress?.total_target ?? 0
                }}章 · 均字{{
                  healthData.progress?.avg_words_per_chapter ?? 0
                }}</span
              >
              <span
                class="dim-badge"
                :class="healthData.progress?.word_health"
                >{{ healthData.progress?.word_health ?? "未知" }}</span
              >
            </div>
            <div class="dim-item">
              <span class="dim-label">👥 角色</span>
              <span class="dim-value"
                >{{ healthData.characters?.active ?? 0 }}/{{
                  healthData.characters?.total ?? 0
                }}活跃</span
              >
            </div>
            <div class="dim-item">
              <span class="dim-label">🎭 伏笔</span>
              <span class="dim-value"
                >{{ healthData.foreshadowing?.planted ?? 0 }}埋 /
                {{ healthData.foreshadowing?.resolved ?? 0 }}收</span
              >
              <span
                class="dim-badge"
                :class="healthData.foreshadowing?.health"
                >{{ healthData.foreshadowing?.health ?? "未知" }}</span
              >
              <span
                v-if="healthData.foreshadowing?.overdue > 0"
                class="dim-warn"
                >⚠️ {{ healthData.foreshadowing.overdue }}逾期</span
              >
            </div>
            <div class="dim-item">
              <span class="dim-label">✅ 质量</span>
              <span class="dim-value">{{
                healthData.quality?.avg_score || "未检测"
              }}</span>
              <span class="dim-badge" :class="healthData.quality?.trend">{{
                healthData.quality?.trend ?? "稳定"
              }}</span>
            </div>
            <div class="dim-item">
              <span class="dim-label">🎵 节奏</span>
              <span class="dim-value"
                >钩子{{ healthData.rhythm?.hook_rate ?? 0 }}% · 冲突{{
                  healthData.rhythm?.conflict_rate ?? 0
                }}%</span
              >
            </div>
          </div>
        </div>
      </div>

      <div id="section-tasks"></div>
      <GenerationTaskCenter
        :novel-id="novelId"
        @open-chapter-number="openChapterByNumber"
        @task-changed="loadNovelDetail"
      />

      <NextBestActionPanel
        :novel-id="novelId"
        @open-chapter="openChapterByNumber"
        @open-readiness="scrollToSection('readiness')"
        @open-generator="showFullGenerator = true"
        @open-export="exportNovel('txt')"
      />

      <div id="section-readiness"></div>
      <PublishReadinessPanel
        :novel-id="novelId"
        @open-chapter-number="openChapterByNumber"
      />

      <div id="section-narrative"></div>
      <NarrativeDiagnosticsPanel :novel-id="novelId" />

      <ChapterInterventionPanel
        :novel-id="novelId"
        @open-chapter="openChapterByNumber"
        @run-checklist="openChapterByNumber"
        @run-quality-check="openChapterByNumber"
      />

      <LlmControlPanel :novel-id="novelId" />

      <div id="section-chapters" class="section gothic-card">
        <div class="section-header">
          <div class="tab-group">
            <button
              class="tab-btn"
              :class="{ active: activeTab === 'chapters' }"
              @click="activeTab = 'chapters'"
            >
              📜 章节
            </button>
            <button
              class="tab-btn"
              :class="{ active: activeTab === 'outlines' }"
              @click="
                activeTab = 'outlines';
                loadOutlines();
              "
            >
              📋 大纲
            </button>
          </div>
          <div>
            <button
              v-if="activeTab === 'chapters'"
              class="btn-gothic btn-small"
              data-testid="create-chapter"
              aria-label="新建章节"
              @click="createNewChapter"
            >
              ➕ 新建章节
            </button>
            <button
              v-if="activeTab === 'outlines'"
              class="btn-gothic btn-small"
              aria-label="添加大纲"
              @click="addOutlineRow"
            >
              ➕ 添加大纲
            </button>
          </div>
        </div>

        <!-- 章节列表 Tab -->
        <template v-if="activeTab === 'chapters'">
          <div v-if="chapters.length === 0" class="empty-hint">
            <p>暂无章节，点击"新建章节"或"生成下一章"开始创作</p>
          </div>

          <div v-else class="chapter-list">
            <div
              v-for="chapter in displayedChapters"
              :key="chapter.id"
              class="chapter-item"
              data-testid="chapter-item"
              @click="openChapter(chapter)"
            >
              <div class="chapter-number">#{{ chapter.chapter_number }}</div>
              <div class="chapter-content">
                <h4>{{ chapter.title }}</h4>
                <p class="chapter-preview">
                  {{ chapter.content?.substring(0, 100) || "暂无内容" }}...
                </p>
                <div class="chapter-meta">
                  <span>字数: {{ chapter.word_count || 0 }}</span>
                  <span>更新: {{ formatDate(chapter.updated_at) }}</span>
                </div>
              </div>
              <div class="chapter-actions">
                <button
                  class="btn-icon"
                  title="编辑"
                  aria-label="编辑章节"
                  @click.stop="editChapter(chapter)"
                >
                  ✏️
                </button>
                <button
                  class="btn-icon"
                  title="删除"
                  aria-label="删除章节"
                  @click.stop="deleteChapter(chapter)"
                >
                  🗑️
                </button>
              </div>
            </div>
            <button
              v-if="chapters.length > chapterDisplayCount"
              class="btn-gothic btn-small load-more-btn"
              aria-label="加载更多章节"
              @click="chapterDisplayCount += 20"
            >
              📖 加载更多（剩余 {{ chapters.length - chapterDisplayCount }} 章）
            </button>
          </div>
        </template>

        <!-- 大纲列表 Tab -->
        <template v-if="activeTab === 'outlines'">
          <div v-if="outlines.length === 0" class="empty-hint">
            <p>暂无大纲，点击"添加大纲"为章节规划内容走向</p>
          </div>
          <div v-else class="outline-list">
            <div v-for="(ol, idx) in outlines" :key="idx" class="outline-item">
              <div class="outline-header">
                <span class="outline-chapter">第{{ ol.chapter_number }}章</span>
                <input
                  v-model="ol.title"
                  class="outline-title-input"
                  placeholder="章节标题"
                />
                <div class="outline-actions">
                  <button
                    class="btn-gothic btn-small"
                    aria-label="保存大纲"
                    @click="saveOutline(ol)"
                  >
                    💾 保存
                  </button>
                  <button
                    class="btn-gothic btn-small btn-danger"
                    aria-label="删除大纲"
                    @click="deleteOutline(ol)"
                  >
                    🗑️
                  </button>
                </div>
              </div>
              <textarea
                v-model="ol.outline"
                class="outline-textarea"
                placeholder="输入本章大纲内容..."
                rows="3"
              ></textarea>
            </div>
          </div>
        </template>
      </div>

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
            v-for="char in characters"
            :key="char.id"
            class="character-card-mini"
          >
            <div class="char-avatar">{{ char.name ? char.name[0] : "?" }}</div>
            <div class="char-info">
              <h4>{{ char.name }}</h4>
              <span class="char-role">{{ char.role }}</span>
              <p class="char-desc">{{ char.description }}</p>
            </div>
          </div>
        </div>
      </div>

      <div id="section-foreshadows" class="section gothic-card">
        <div class="section-header">
          <h3>🎭 伏笔管理</h3>
          <div class="foreshadow-actions">
            <button
              class="btn-gothic btn-small"
              aria-label="添加伏笔"
              @click="showForeshadowDialog = true"
            >
              ➕ 添加伏笔
            </button>
            <button
              class="btn-gothic btn-small"
              aria-label="刷新伏笔"
              @click="loadForeshadows"
            >
              🔄 刷新
            </button>
          </div>
        </div>

        <div v-if="urgentForeshadows.length > 0" class="urgent-foreshadows">
          <h4 class="urgent-title">⚠️ 需要回收的伏笔</h4>
          <div
            v-for="fs in urgentForeshadows"
            :key="fs.memory_key"
            class="foreshadow-item urgent"
          >
            <div class="fs-desc">{{ fs.description }}</div>
            <div class="fs-meta">
              <span class="fs-badge" :class="fs.urgency">{{
                fs.urgency === "overdue" ? "已逾期" : "即将到期"
              }}</span>
              <span>埋设于第{{ fs.chapter_planted }}章</span>
            </div>
            <button
              class="btn-gothic btn-small"
              aria-label="标记回收"
              @click="resolveForeshadow(fs)"
            >
              ✅ 标记回收
            </button>
          </div>
        </div>

        <div v-if="foreshadows.length === 0" class="empty-hint">
          <p>暂无伏笔记录。伏笔可以让故事更有深度和悬念。</p>
        </div>

        <div v-else class="foreshadow-list">
          <div
            v-for="fs in foreshadows"
            :key="fs.memory_key || fs.id"
            class="foreshadow-item"
            :class="fs.status"
          >
            <div class="fs-header">
              <span class="fs-status-badge" :class="fs.status">{{
                foreshadowStatusText(fs.status)
              }}</span>
              <span v-if="fs.importance" class="fs-importance">{{
                fs.importance === "high"
                  ? "🔴"
                  : fs.importance === "normal"
                    ? "🟡"
                    : "🟢"
              }}</span>
            </div>
            <div class="fs-desc">{{ fs.description }}</div>
            <div class="fs-meta">
              <span>埋设：第{{ fs.chapter_planted }}章</span>
              <span v-if="fs.expected_payoff_chapter"
                >预计回收：第{{ fs.expected_payoff_chapter }}章</span
              >
              <span v-if="fs.actual_payoff_chapter"
                >实际回收：第{{ fs.actual_payoff_chapter }}章</span
              >
            </div>
            <div v-if="fs.status !== 'resolved'" class="fs-actions">
              <button
                class="btn-gothic btn-small"
                aria-label="标记回收"
                @click="resolveForeshadow(fs)"
              >
                ✅ 回收
              </button>
            </div>
          </div>
        </div>
      </div>

      <div
        v-if="showForeshadowDialog"
        class="modal-overlay"
        @click.self="showForeshadowDialog = false"
      >
        <div
          class="modal-content gothic-card"
          role="dialog"
          aria-modal="true"
          aria-label="添加伏笔"
        >
          <div class="modal-header">
            <h3>🎭 添加伏笔</h3>
            <button
              class="close-btn"
              aria-label="关闭"
              @click="showForeshadowDialog = false"
            >
              ×
            </button>
          </div>
          <div class="form-group">
            <label>伏笔描述</label>
            <textarea
              v-model="newForeshadow.description"
              class="input-gothic"
              rows="3"
              placeholder="描述这个伏笔的内容..."
            ></textarea>
          </div>
          <div class="form-group">
            <label>埋设章节</label>
            <input
              v-model.number="newForeshadow.chapter_planted"
              type="number"
              class="input-gothic"
              min="1"
            />
          </div>
          <div class="form-group">
            <label>预计回收章节（可选）</label>
            <input
              v-model.number="newForeshadow.expected_payoff_chapter"
              type="number"
              class="input-gothic"
              min="1"
            />
          </div>
          <div class="form-group">
            <label>重要程度</label>
            <select v-model="newForeshadow.importance" class="input-gothic">
              <option value="high">🔴 高</option>
              <option value="normal">🟡 中</option>
              <option value="low">🟢 低</option>
            </select>
          </div>
          <div class="modal-footer">
            <button
              class="btn-gothic"
              aria-label="取消"
              @click="showForeshadowDialog = false"
            >
              取消
            </button>
            <button
              class="btn-gothic btn-primary"
              aria-label="创建伏笔"
              @click="createForeshadow"
            >
              🎭 创建伏笔
            </button>
          </div>
        </div>
      </div>
    </div>

    <div v-else class="loading-state">
      <div class="spinner"></div>
      <p>加载中...</p>
    </div>

    <!-- 一键生成全书对话框 -->
    <FullNovelGenerator
      :novel-id="novelId"
      :visible="showFullGenerator"
      @close="showFullGenerator = false"
      @success="loadNovelDetail"
    />
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from "vue";
import { useRoute, useRouter } from "vue-router";
import axios from "../utils/axios";
import { formatDate } from "../utils/constants";
import { useNovelStore } from "../stores/novel";
import { useChapterStore } from "../stores/chapter";
import { useCharacterStore } from "../stores/character";
import { usePresetStore } from "../stores/preset";
import { showToast } from "../utils/toast";
import { useConfirm } from "../composables/useConfirm";
import FullNovelGenerator from "../components/FullNovelGenerator.vue";
import GenerationTaskCenter from "../components/GenerationTaskCenter.vue";
import PublishReadinessPanel from "../components/PublishReadinessPanel.vue";
import NarrativeDiagnosticsPanel from "../components/NarrativeDiagnosticsPanel.vue";
import ChapterInterventionPanel from "../components/ChapterInterventionPanel.vue";
import LlmControlPanel from "../components/LlmControlPanel.vue";
import NextBestActionPanel from "../components/NextBestActionPanel.vue";

const route = useRoute();
const router = useRouter();
const novelStore = useNovelStore();
const chapterStore = useChapterStore();
const characterStore = useCharacterStore();
const presetStore = usePresetStore();
const { confirm } = useConfirm();

const chapterDisplayCount = ref(20);
const displayedChapters = computed(() =>
  chapters.value.slice(0, chapterDisplayCount.value),
);
const activeTab = ref("chapters");
const outlines = ref([]);

const novelId = computed(() => route.params.id);
const novel = computed(() => novelStore.currentNovel);
const chapters = computed(() => chapterStore.chapters);
const characters = computed(() => characterStore.characters);
const showFullGenerator = ref(false);
const generatingChapter = ref(false);
const exportingNovel = ref(false);
const foreshadows = ref([]);
const urgentForeshadows = ref([]);
const showForeshadowDialog = ref(false);
const healthData = ref(null);
const newForeshadow = ref({
  description: "",
  chapter_planted: 1,
  expected_payoff_chapter: null,
  importance: "normal",
});

const totalWords = computed(() => {
  return chapters.value.reduce((sum, ch) => sum + (ch.word_count || 0), 0);
});

const healthLevel = computed(() => {
  if (!healthData.value) return "";
  const s = healthData.value.overall_health;
  if (s >= 80) return "good";
  if (s >= 60) return "warning";
  return "danger";
});

// 加载小说详情
async function loadNovelDetail() {
  if (!novelId.value) {
    console.error("小说ID不存在");
    showToast("无效的小说ID", "error");
    return;
  }

  try {
    const n = await novelStore.fetchNovelById(novelId.value);
    if (n && n.genre && typeof n.genre === "string") {
      novelStore.currentNovel.genreArray = n.genre
        .split(",")
        .map((g) => g.trim())
        .filter((g) => g);
    }
    await chapterStore.fetchChapters(novelId.value);
    await characterStore.fetchCharacters(novelId.value);
    await loadForeshadows();
    await loadHealthData();
  } catch (error) {
    showToast(
      "加载失败: " + (error.response?.data?.detail || error.message),
      "error",
    );
  }
}

// 进入编辑器
function enterEditor() {
  router.push({
    path: "/editor",
    query: { novel_id: novelId.value },
  });
}

// 生成下一章
async function generateNextChapter() {
  const ok = await confirm("确定要使用AI生成下一章吗？这将消耗API额度。", {
    title: "AI生成",
    type: "info",
  });
  if (!ok) {
    return;
  }

  generatingChapter.value = true;
  try {
    const nextNum = (chapters.value.length || 0) + 1;
    const genre = novel.value?.genre || "";

    let worldSetting = "";
    let genreRules = "";
    try {
      const wsData = await presetStore.fetchWorldSettings(genre);
      worldSetting = wsData.template || "";
      genreRules = wsData.power_system || "";
    } catch (e) {
      showToast("世界观预设加载失败，将使用默认设置", "info");
    }

    const charsInfo = characters.value
      .map((c) => `${c.name}(${c.role}): ${c.description || ""}`)
      .join("; ");

    const response = await axios.post("/ai/generate-chapter", {
      novel_id: novelId.value,
      chapter_title: `第${nextNum}章`,
      chapter_number: nextNum,
      outline: "",
      previous_chapter: "",
      genre: genre,
      world_setting: worldSetting,
      characters_info: charsInfo,
    });

    const generatedContent =
      response.data.data?.content || response.data.content || "";

    if (generatedContent) {
      await chapterStore.createChapter({
        novel_id: novelId.value,
        chapter_number: nextNum,
        title: `第${nextNum}章`,
        content: generatedContent,
        word_count: generatedContent.length,
      });
      showToast(`第${nextNum}章生成并保存成功！`, "success");
    } else {
      showToast("生成成功但内容为空", "warning");
    }

    await loadNovelDetail();

    // 询问是否进入编辑器查看
    if (
      await confirm("章节已生成，是否立即查看？", {
        title: "查看章节",
        confirmText: "立即查看",
        cancelText: "稍后",
      })
    ) {
      enterEditor();
    }
  } catch (error) {
    console.error("生成章节失败:", error);
    showToast(
      "生成失败: " + (error.response?.data?.detail || "未知错误"),
      "error",
    );
  } finally {
    generatingChapter.value = false;
  }
}

// 编辑小说
function editNovel() {
  router.push({
    path: "/editor",
    query: { novel_id: novelId.value },
  });
}

// 删除小说
async function deleteNovel() {
  if (!novel.value) return;
  const ok = await confirm(
    `确定要删除"${novel.value.title}"吗？此操作不可恢复！`,
    { title: "删除小说", type: "danger" },
  );
  if (!ok) {
    return;
  }

  try {
    await novelStore.deleteNovel(novelId.value);
    showToast("小说已删除", "success");
    router.push("/novels");
  } catch (error) {
    console.error("删除失败:", error);
    showToast("删除失败", "error");
  }
}

async function exportNovel(format = "txt") {
  exportingNovel.value = true;
  try {
    showToast("正在导出...", "info");
    const res = await axios.get(`/chapters/export/${novelId.value}`, {
      params: { format },
    });

    const data = res.data.data || res.data;
    let content = "";
    let filename = "";
    let mimeType = "";

    if (format === "markdown") {
      content = data.content || data;
      filename = `${novel.value.title}.md`;
      mimeType = "text/markdown";
    } else {
      content = data.content || data;
      filename = `${novel.value.title}.txt`;
      mimeType = "text/plain";
    }

    const blob = new Blob([content], { type: mimeType + ";charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);

    showToast(`已导出为 ${format.toUpperCase()} 格式`, "success");
  } catch (error) {
    console.error("导出失败:", error);
    showToast(
      "导出失败: " + (error.response?.data?.detail || "未知错误"),
      "error",
    );
  } finally {
    exportingNovel.value = false;
  }
}

// 新建章节
async function createNewChapter() {
  try {
    const nextNum =
      chapters.value.length > 0
        ? Math.max(...chapters.value.map((c) => c.chapter_number)) + 1
        : 1;
    const res = await axios.post("/chapters/", {
      novel_id: novelId.value,
      chapter_number: nextNum,
      title: `第${nextNum}章`,
      content: "",
    });
    if (res.data.success) {
      showToast("新章节已创建", "success");
      await loadNovelDetail();
      enterEditor();
    }
  } catch (error) {
    showToast(
      "创建章节失败: " + (error.response?.data?.detail || "请重试"),
      "error",
    );
  }
}

async function loadForeshadows() {
  try {
    const [fsRes, urgentRes] = await Promise.all([
      axios.get(`/chapters/foreshadows/${novelId.value}`),
      axios.get(`/chapters/foreshadows-urgent/${novelId.value}`, {
        params: { current_chapter: chapters.value.length },
      }),
    ]);
    foreshadows.value = fsRes.data.data || [];
    urgentForeshadows.value = urgentRes.data.data || [];
  } catch (error) {
    console.error("加载伏笔失败:", error);
    showToast("加载伏笔数据失败", "warning");
  }
}

async function createForeshadow() {
  if (!newForeshadow.value.description.trim()) {
    showToast("请输入伏笔描述", "warning");
    return;
  }
  try {
    await axios.post("/chapters/foreshadows", {
      novel_id: novelId.value,
      ...newForeshadow.value,
    });
    showToast("伏笔已创建", "success");
    showForeshadowDialog.value = false;
    newForeshadow.value = {
      description: "",
      chapter_planted: 1,
      expected_payoff_chapter: null,
      importance: "normal",
    };
    await loadForeshadows();
  } catch (error) {
    showToast("创建伏笔失败", "error");
  }
}

async function resolveForeshadow(fs) {
  const currentChapter = chapters.value.length;
  try {
    await axios.put(`/chapters/foreshadows/${novelId.value}/${fs.memory_key}`, {
      status: "resolved",
      actual_payoff_chapter: currentChapter,
    });
    showToast("伏笔已标记为回收", "success");
    await loadForeshadows();
  } catch (error) {
    showToast("更新伏笔失败", "error");
  }
}

function foreshadowStatusText(status) {
  const map = { planted: "已埋设", resolved: "已回收", abandoned: "已放弃" };
  return map[status] || status;
}

async function loadHealthData() {
  try {
    const res = await axios.get(`/novels/health/${novelId.value}`);
    healthData.value = res.data.data || res.data;
  } catch (error) {
    console.error("加载健康度失败:", error);
    showToast("加载健康度数据失败", "warning");
  }
}

// 打开章节
function openChapter(chapter) {
  router.push({
    path: "/editor",
    query: {
      novel_id: novelId.value,
      chapter_id: chapter.id,
    },
  });
}

function openChapterByNumber(chapterNumber) {
  const found = chapters.value.find(
    (ch) => Number(ch.chapter_number) === Number(chapterNumber),
  );
  if (found) {
    openChapter(found);
    return;
  }
  router.push({
    path: "/editor",
    query: { novel_id: novelId.value },
  });
}

// 编辑章节
function editChapter(chapter) {
  openChapter(chapter);
}

// 删除章节
async function deleteChapter(chapter) {
  const ok = await confirm(`确定要删除"${chapter.title}"吗？`, {
    title: "删除章节",
    type: "danger",
  });
  if (!ok) {
    return;
  }

  try {
    await chapterStore.deleteChapter(chapter.id);
    showToast("章节已删除", "success");
    await loadNovelDetail();
  } catch (error) {
    console.error("删除失败:", error);
    showToast("删除失败", "error");
  }
}

async function loadOutlines() {
  if (!novelId.value) return;
  try {
    const res = await axios.get(`/chapters/outlines/${novelId.value}`);
    if (res.data?.success) {
      outlines.value = res.data.data || [];
    }
  } catch (error) {
    console.error("加载大纲失败:", error);
    showToast("加载大纲失败", "warning");
  }
}

function addOutlineRow() {
  const nextNum =
    outlines.value.length > 0
      ? Math.max(...outlines.value.map((o) => o.chapter_number || 0)) + 1
      : chapters.value.length + 1;
  outlines.value.push({
    chapter_number: nextNum,
    title: "",
    outline: "",
    isNew: true,
  });
}

async function saveOutline(ol) {
  if (!novelId.value) return;
  try {
    await axios.put(
      `/chapters/outlines/${novelId.value}/${ol.chapter_number}`,
      {
        title: ol.title || "",
        outline: ol.outline || "",
      },
    );
    ol.isNew = false;
    showToast("大纲已保存", "success");
    await loadOutlines();
  } catch (error) {
    console.error("保存大纲失败:", error);
    showToast("保存大纲失败", "error");
  }
}

async function deleteOutline(ol) {
  const ok = await confirm("确定要删除此大纲吗？", {
    title: "删除大纲",
    type: "danger",
  });
  if (!ok) return;
  try {
    await axios.delete(
      `/chapters/outlines/${novelId.value}/${ol.chapter_number}`,
    );
    showToast("大纲已删除", "success");
    await loadOutlines();
  } catch (error) {
    console.error("删除大纲失败:", error);
    showToast("删除大纲失败", "error");
  }
}

function scrollToSection(section) {
  const el = document.getElementById(`section-${section}`);
  if (el) {
    el.scrollIntoView({ behavior: "smooth", block: "start" });
  }
}

onMounted(async () => {
  await loadNovelDetail();
  if (route.hash === "#section-tasks") {
    scrollToSection("tasks");
  } else if (route.hash === "#section-readiness") {
    scrollToSection("readiness");
  } else if (route.hash === "#section-narrative") {
    scrollToSection("narrative");
  }
});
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

.novel-header {
  display: flex;
  gap: 30px;
  margin-bottom: 20px;
  padding: 30px;
}

.novel-cover {
  flex-shrink: 0;
}

.cover-placeholder {
  width: 150px;
  height: 200px;
  background: linear-gradient(135deg, var(--bg-secondary), var(--bg-tertiary));
  border: 2px solid var(--border-cinnabar);
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 64px;
}

.novel-info {
  flex: 1;
}

.novel-info h1 {
  margin-bottom: 15px;
  font-size: 32px;
}

.meta-tags {
  display: flex;
  gap: 10px;
  margin-bottom: 15px;
  flex-wrap: wrap;
}

.tag {
  padding: 4px 12px;
  border-radius: 4px;
  font-size: 13px;
  background: var(--bg-tertiary);
  border: 1px solid var(--border-cinnabar);
}

.tag.genre {
  background: rgba(184, 50, 40, 0.2);
  border-color: var(--cinnabar);
  color: var(--cinnabar);
}

.description {
  color: var(--ink-light);
  line-height: 1.8;
  margin-bottom: 20px;
}

.action-buttons {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}

.btn-primary {
  background: linear-gradient(135deg, var(--cinnabar-dark), var(--cinnabar));
  border-color: var(--cinnabar);
}

.btn-danger {
  border-color: #ff4444;
  color: #ff4444;
}

.btn-danger:hover {
  background: rgba(255, 68, 68, 0.1);
}

.generating-hint {
  width: 100%;
  margin-top: 4px;
  font-size: 12px;
  color: var(--text-secondary, #8b7e74);
  font-style: italic;
  display: flex;
  align-items: center;
  gap: 4px;
  animation: fadeIn 0.5s ease;
}

.stats-row {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: 15px;
  margin-bottom: 20px;
}

.stat-box {
  text-align: center;
  padding: 20px;
}

.stat-icon {
  font-size: 32px;
  margin-bottom: 10px;
}

.stat-value {
  font-size: 28px;
  color: var(--cinnabar);
  font-weight: bold;
  margin-bottom: 5px;
}

.stat-label {
  color: var(--ink-light);
  font-size: 13px;
}

.stat-box.clickable {
  cursor: pointer;
  transition: all 0.3s;
}

.stat-box.clickable:hover {
  border-color: var(--cinnabar);
  transform: translateY(-3px);
  box-shadow: var(--shadow-cinnabar);
}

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

.chapter-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.chapter-item {
  display: flex;
  gap: 15px;
  padding: 15px;
  background: var(--bg-tertiary);
  border: 1px solid var(--border-cinnabar);
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.3s;
}

.chapter-item:hover {
  border-color: var(--cinnabar);
  transform: translateX(5px);
  box-shadow: var(--shadow-cinnabar);
}

.chapter-number {
  flex-shrink: 0;
  width: 40px;
  height: 40px;
  background: var(--cinnabar-dark);
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: bold;
  color: var(--paper-white);
}

.chapter-content {
  flex: 1;
}

.load-more-btn {
  display: block;
  width: 100%;
  margin-top: 12px;
  text-align: center;
}

.chapter-content h4 {
  margin: 0 0 5px 0;
  color: var(--paper-white);
}

.chapter-preview {
  color: var(--ink-medium);
  font-size: 13px;
  margin: 0 0 8px 0;
  line-height: 1.5;
}

.chapter-meta {
  display: flex;
  gap: 15px;
  font-size: 12px;
  color: var(--ink-light);
}

.chapter-actions {
  display: flex;
  gap: 5px;
}

.btn-icon {
  background: transparent;
  border: none;
  cursor: pointer;
  font-size: 16px;
  padding: 5px;
  border-radius: 4px;
  transition: background 0.2s;
}

.btn-icon:hover {
  background: rgba(184, 50, 40, 0.2);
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

@media (max-width: 768px) {
  .novel-header {
    flex-direction: column;
  }

  .cover-placeholder {
    width: 100%;
    height: 150px;
  }

  .action-buttons {
    flex-direction: column;
  }

  .character-grid {
    grid-template-columns: 1fr;
  }
}

.foreshadow-actions {
  display: flex;
  gap: 8px;
}

.urgent-foreshadows {
  background: rgba(255, 193, 7, 0.08);
  border: 1px solid rgba(255, 193, 7, 0.3);
  border-radius: 6px;
  padding: 14px;
  margin-bottom: 16px;
}
.urgent-title {
  color: #ffc107;
  margin: 0 0 10px 0;
  font-size: 14px;
}

.foreshadow-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.foreshadow-item {
  padding: 12px 14px;
  background: rgba(0, 0, 0, 0.2);
  border-radius: 6px;
  border-left: 3px solid var(--border-gold);
}
.foreshadow-item.planted {
  border-left-color: var(--gold-accent);
}
.foreshadow-item.resolved {
  border-left-color: #4caf50;
  opacity: 0.7;
}
.foreshadow-item.urgent {
  border-left-color: #ffc107;
  background: rgba(255, 193, 7, 0.05);
}

.fs-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
}
.fs-status-badge {
  font-size: 11px;
  padding: 2px 8px;
  border-radius: 10px;
  font-weight: 600;
  letter-spacing: 0.5px;
}
.fs-status-badge.planted {
  background: rgba(212, 168, 67, 0.2);
  color: var(--gold-light);
}
.fs-status-badge.resolved {
  background: rgba(76, 175, 80, 0.2);
  color: #81c784;
}
.fs-status-badge.abandoned {
  background: rgba(158, 158, 158, 0.2);
  color: #9e9e9e;
}

.fs-badge {
  font-size: 11px;
  padding: 2px 8px;
  border-radius: 10px;
  font-weight: 600;
}
.fs-badge.overdue {
  background: rgba(244, 67, 54, 0.2);
  color: #ef5350;
}
.fs-badge.warning {
  background: rgba(255, 193, 7, 0.2);
  color: #ffc107;
}

.fs-desc {
  color: var(--paper-white);
  font-size: 14px;
  margin-bottom: 6px;
  line-height: 1.5;
}
.fs-meta {
  display: flex;
  gap: 14px;
  color: var(--ink-light);
  font-size: 12px;
  flex-wrap: wrap;
}
.fs-actions {
  margin-top: 8px;
}

.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.85);
  backdrop-filter: blur(6px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 9999;
}
.modal-content {
  width: 90%;
  max-width: 500px;
  max-height: 85vh;
  overflow-y: auto;
  padding: 24px;
}
.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--border-gold);
}
.modal-header h3 {
  margin: 0;
  color: var(--cinnabar);
}
.close-btn {
  background: none;
  border: none;
  color: var(--ink-light);
  font-size: 28px;
  cursor: pointer;
  line-height: 1;
}
.close-btn:hover {
  color: var(--cinnabar);
}
.form-group {
  margin-bottom: 16px;
}
.form-group label {
  display: block;
  color: var(--paper-white);
  margin-bottom: 6px;
  font-size: 13px;
  font-weight: 600;
}
.input-gothic {
  width: 100%;
  padding: 10px 12px;
  background: var(--bg-dark);
  border: 1px solid var(--border-gold);
  border-radius: 4px;
  color: var(--paper-white);
  font-size: 14px;
  font-family: var(--font-primary);
  box-sizing: border-box;
}
.input-gothic:focus {
  outline: none;
  border-color: var(--gold-accent);
  box-shadow: 0 0 8px rgba(212, 168, 67, 0.15);
}
.modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  margin-top: 20px;
  padding-top: 12px;
  border-top: 1px solid var(--border-ink);
}

.health-panel {
  margin-top: 16px;
}
.health-overview {
  display: flex;
  gap: 24px;
  align-items: flex-start;
}
.health-score {
  display: flex;
  align-items: baseline;
  gap: 4px;
  padding: 16px 24px;
  border-radius: 8px;
  font-weight: 700;
  min-width: 100px;
  justify-content: center;
}
.health-score.good {
  background: rgba(76, 175, 80, 0.15);
  color: #81c784;
}
.health-score.warning {
  background: rgba(255, 193, 7, 0.15);
  color: #ffc107;
}
.health-score.danger {
  background: rgba(244, 67, 54, 0.15);
  color: #ef5350;
}
.score-number {
  font-size: 36px;
}
.score-label {
  font-size: 14px;
  opacity: 0.7;
}

.health-dimensions {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.dim-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 12px;
  background: rgba(0, 0, 0, 0.15);
  border-radius: 4px;
  font-size: 13px;
}
.dim-label {
  color: var(--paper-white);
  font-weight: 600;
  min-width: 60px;
}
.dim-value {
  color: var(--gold-light);
}
.dim-detail {
  color: var(--ink-light);
  font-size: 12px;
}
.dim-badge {
  font-size: 11px;
  padding: 1px 8px;
  border-radius: 10px;
  font-weight: 600;
}
.dim-badge.优秀,
.dim-badge.健康,
.dim-badge.上升 {
  background: rgba(76, 175, 80, 0.2);
  color: #81c784;
}
.dim-badge.良好,
.dim-badge.稳定 {
  background: rgba(212, 168, 67, 0.2);
  color: var(--gold-light);
}
.dim-badge.不足,
.dim-badge.警告,
.dim-badge.下降 {
  background: rgba(255, 193, 7, 0.2);
  color: #ffc107;
}
.dim-badge.危险 {
  background: rgba(244, 67, 54, 0.2);
  color: #ef5350;
}
.dim-warn {
  color: #ffc107;
  font-size: 12px;
}

@media (max-width: 768px) {
  .health-overview {
    flex-direction: column;
  }
  .health-score {
    align-self: center;
  }
}

.tab-group {
  display: flex;
  gap: 0;
  border-bottom: 2px solid rgba(255, 255, 255, 0.1);
}
.tab-btn {
  padding: 8px 20px;
  background: transparent;
  border: none;
  color: rgba(255, 255, 255, 0.5);
  font-size: 15px;
  cursor: pointer;
  border-bottom: 2px solid transparent;
  margin-bottom: -2px;
  transition: all 0.2s;
}
.tab-btn:hover {
  color: rgba(255, 255, 255, 0.8);
}
.tab-btn.active {
  color: var(--accent, #c9a96e);
  border-bottom-color: var(--accent, #c9a96e);
}
.outline-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.outline-item {
  background: rgba(0, 0, 0, 0.2);
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 8px;
  padding: 12px;
}
.outline-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 8px;
}
.outline-chapter {
  font-weight: bold;
  color: var(--accent, #c9a96e);
  min-width: 60px;
}
.outline-title-input {
  flex: 1;
  background: rgba(0, 0, 0, 0.3);
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 4px;
  padding: 6px 10px;
  color: #fff;
  font-size: 14px;
}
.outline-title-input:focus {
  outline: none;
  border-color: var(--accent, #c9a96e);
}
.outline-actions {
  display: flex;
  gap: 6px;
}
.outline-textarea {
  width: 100%;
  background: rgba(0, 0, 0, 0.3);
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 4px;
  padding: 8px 10px;
  color: #fff;
  font-size: 13px;
  line-height: 1.6;
  resize: vertical;
  font-family: inherit;
}
.outline-textarea:focus {
  outline: none;
  border-color: var(--accent, #c9a96e);
}
</style>
