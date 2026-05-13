<template>
  <div class="novels-page">
    <!-- 页面头部 -->
    <div class="page-header">
      <h2 class="title-gothic">📚 我的小说</h2>
      <button
        class="btn-gothic"
        data-testid="create-novel-open"
        aria-label="创建新小说"
        @click="showCreateDialog = true"
      >
        ✨ 创建新小说
      </button>
    </div>

    <!-- 加载中 -->
    <div v-if="loading" class="loading-container">
      <div class="loading-gothic"></div>
    </div>

    <!-- 空状态 -->
    <EmptyState
      v-else-if="novels.length === 0"
      icon="📚"
      title="尚无书卷"
      description="点击上方按钮开卷创作..."
      action-text="✨ 创建新小说"
      @action="showCreateDialog = true"
    />

    <!-- 小说列表 -->
    <div v-else class="novel-grid">
      <div
        v-for="novel in novels"
        :key="novel.id"
        class="novel-card gothic-card"
        data-testid="novel-card"
        @click="viewNovel(novel)"
      >
        <h3 class="cinnabar-text" style="margin-bottom: 10px">
          {{ novel.title }}
        </h3>
        <p
          style="color: var(--ink-light); font-size: 14px; margin-bottom: 15px"
        >
          作者: {{ novel.author || "未设置" }}
        </p>
        <div class="novel-meta">
          <div class="genre-tags-display">
            <span
              v-for="(genre, index) in getGenreList(novel.genre)"
              :key="index"
              class="genre-tag-small"
            >
              {{ genre }}
            </span>
          </div>
          <span class="date">{{ formatDate(novel.created_at) }}</span>
        </div>
        <div class="card-actions" @click.stop>
          <button
            class="btn-small"
            aria-label="编辑小说"
            @click="editNovel(novel)"
          >
            ✏️ 编辑
          </button>
          <button
            class="btn-small btn-delete"
            aria-label="删除小说"
            @click="confirmDelete(novel)"
          >
            🗑️ 删除
          </button>
        </div>
      </div>
    </div>

    <!-- 创建对话框 -->
    <GothicModal v-model="showCreateDialog" title="✨ 创建新小说">
      <div class="form-group">
        <label>标题 *</label>
        <input
          v-model="createForm.title"
          class="input-gothic"
          data-testid="create-novel-title"
          placeholder="输入小说标题..."
          @keyup.enter="createNovel"
        />
      </div>

      <div class="form-group">
        <label>作者</label>
        <input
          v-model="createForm.author"
          class="input-gothic"
          data-testid="create-novel-author"
          placeholder="您的笔名..."
        />
      </div>

      <div class="form-group">
        <label>类型（可多选，也可自定义输入）</label>
        <div class="genre-selector">
          <div class="genre-tags">
            <span
              v-for="genre in presetGenres"
              :key="genre.value"
              class="genre-tag"
              :class="{ selected: createForm.genres.includes(genre.value) }"
              @click="toggleGenre(genre.value)"
            >
              {{ genre.label }}
            </span>
          </div>

          <div class="custom-genre-input">
            <input
              v-model="customGenre"
              class="input-gothic"
              data-testid="create-novel-custom-genre"
              placeholder="输入自定义类型（如：赛博朋克、废土...）"
              @keyup.enter="addCustomGenre"
            />
            <button
              class="btn-small"
              data-testid="create-novel-add-genre"
              style="margin-left: 8px"
              aria-label="添加自定义类型"
              @click="addCustomGenre"
            >
              ➕ 添加
            </button>
          </div>

          <div v-if="createForm.genres.length > 0" class="selected-genres">
            <span>已选：</span>
            <span
              v-for="(genre, index) in createForm.genres"
              :key="index"
              class="selected-tag"
            >
              {{ genre }}
              <button
                class="remove-btn"
                aria-label="移除类型"
                @click="removeGenre(index)"
              >
                ×
              </button>
            </span>
            <button
              v-if="createForm.genres.length > 0 && !quickSetupData"
              class="btn-quick-setup"
              aria-label="快速配置"
              @click="applyQuickSetup"
            >
              ⚡ 快速配置
            </button>
          </div>
          <div v-if="quickSetupData" class="quick-setup-preview">
            <span class="qs-label">📋 推荐配置：</span>
            <span class="qs-item"
              >风格: {{ quickSetupData.recommended_writing_style }}</span
            >
            <span class="qs-item"
              >结构: {{ quickSetupData.recommended_plot_structure }}</span
            >
            <span class="qs-item"
              >节奏: {{ quickSetupData.recommended_thrill_density }}</span
            >
          </div>
        </div>
      </div>

      <div
        v-if="createForm.title.trim() && createForm.genres.length > 0"
        class="form-group"
      >
        <label>🎯 创意变体</label>
        <button
          class="btn-gothic btn-variant-gen"
          :disabled="variantLoading"
          aria-label="生成变体方案"
          @click="generateVariants"
        >
          {{ variantLoading ? "⏳ 生成中..." : "🎲 生成3个创意变体" }}
        </button>
        <div v-if="variants.length > 0" class="variant-cards">
          <div
            v-for="v in variants"
            :key="v.variant_id"
            class="variant-card"
            :class="{
              selected:
                selectedVariant && selectedVariant.variant_id === v.variant_id,
            }"
            @click="selectVariant(v)"
          >
            <div class="variant-header">
              <span class="variant-name">{{ v.variant_name }}</span>
              <span class="variant-tone">{{ v.tone }}</span>
            </div>
            <div class="variant-body">
              <p class="variant-concept">{{ v.core_concept }}</p>
              <p class="variant-conflict">⚡ {{ v.main_conflict }}</p>
              <p class="variant-protagonist">👤 {{ v.protagonist_type }}</p>
              <p class="variant-arc">📖 {{ v.story_arc }}</p>
              <p class="variant-hook">🪝 {{ v.hook }}</p>
              <p class="variant-unique">✨ {{ v.unique_element }}</p>
            </div>
            <div
              v-if="
                selectedVariant && selectedVariant.variant_id === v.variant_id
              "
              class="variant-check"
            >
              ✅ 已选择
            </div>
          </div>
        </div>
        <p v-if="variants.length > 0 && !selectedVariant" class="variant-hint">
          👆 点击选择一个创意方向（可选，不选则自动匹配）
        </p>
      </div>

      <template #footer>
        <button
          class="btn-gothic"
          data-testid="create-novel-submit"
          :disabled="!createForm.title.trim()"
          aria-label="创建"
          @click="createNovel"
        >
          ✨ 创建
        </button>
        <button
          class="btn-gothic"
          style="border-color: var(--ink-medium)"
          aria-label="取消"
          @click="closeDialog"
        >
          取消
        </button>
      </template>
    </GothicModal>

    <!-- 编辑对话框 -->
    <GothicModal v-model="showEditDialog" title="✏️ 编辑小说">
      <div class="form-group">
        <label>标题 *</label>
        <input
          v-model="currentNovel.title"
          class="input-gothic"
          placeholder="输入小说标题..."
        />
      </div>

      <div class="form-group">
        <label>作者</label>
        <input
          v-model="currentNovel.author"
          class="input-gothic"
          placeholder="您的笔名..."
        />
      </div>

      <div class="form-group">
        <label>类型（可多选）</label>
        <div class="genre-selector">
          <div class="genre-tags">
            <span
              v-for="genre in presetGenres"
              :key="genre.value"
              class="genre-tag"
              :class="{
                selected:
                  currentNovel.genres &&
                  currentNovel.genres.includes(genre.value),
              }"
              @click="toggleEditGenre(genre.value)"
            >
              {{ genre.label }}
            </span>
          </div>

          <div class="custom-genre-input">
            <input
              v-model="customEditGenre"
              class="input-gothic"
              placeholder="输入自定义类型..."
              @keyup.enter="addCustomEditGenre"
            />
            <button
              class="btn-small"
              aria-label="添加自定义类型"
              @click="addCustomEditGenre"
            >
              ➕ 添加
            </button>
          </div>

          <div
            v-if="currentNovel.genres && currentNovel.genres.length > 0"
            class="selected-genres"
          >
            <span>已选：</span>
            <span
              v-for="(genre, index) in currentNovel.genres"
              :key="index"
              class="selected-tag"
            >
              {{ genre }}
              <button
                class="remove-btn"
                aria-label="移除类型"
                @click="removeEditGenre(index)"
              >
                ×
              </button>
            </span>
          </div>
        </div>
      </div>

      <template #footer>
        <button
          class="btn-gothic"
          :disabled="!currentNovel.title.trim()"
          aria-label="保存"
          @click="updateNovel"
        >
          保存
        </button>
        <button
          class="btn-gothic"
          style="border-color: var(--ink-medium)"
          aria-label="取消"
          @click="closeDialog"
        >
          取消
        </button>
      </template>
    </GothicModal>

    <!-- 删除确认对话框 -->
    <GothicModal
      v-model="showDeleteDialog"
      title="⚠️ 确认删除"
      max-width="400px"
      :closable="false"
    >
      <p style="color: var(--ink-light); line-height: 1.6">
        确定要删除《{{ deleteTarget?.title }}》吗？<br />
        此操作不可恢复！
      </p>
      <template #footer>
        <button
          class="btn-gothic"
          style="background: var(--cinnabar-dark)"
          aria-label="确认删除"
          @click="deleteNovel"
        >
          🗑️ 确认删除
        </button>
        <button
          class="btn-gothic"
          style="border-color: var(--ink-medium)"
          aria-label="取消"
          @click="showDeleteDialog = false"
        >
          取消
        </button>
      </template>
    </GothicModal>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from "vue";
import { useRouter } from "vue-router";
import { useNovelStore } from "../stores/novel";
import { usePresetStore } from "../stores/preset";
import EmptyState from "../components/EmptyState.vue";
import GothicModal from "../components/GothicModal.vue";
import { GENRE_LIST, formatDate } from "../utils/constants";

const router = useRouter();
const novelStore = useNovelStore();
const presetStore = usePresetStore();
import { showToast } from "../utils/toast";
import axios from "../utils/axios";

const novels = computed(() => novelStore.novels);
const loading = computed(() => novelStore.loading);

const presetGenres = computed(() => {
  const genres = presetStore.genres;
  if (genres && Object.keys(genres).length > 0) {
    return Object.entries(genres).map(([key, val]) => ({
      value: key,
      label: val.label || key,
    }));
  }
  return GENRE_LIST;
});
const showCreateDialog = ref(false);
const showEditDialog = ref(false);
const showDeleteDialog = ref(false);
const currentNovel = ref({});
const deleteTarget = ref(null);
const quickSetupData = ref(null);
const variantLoading = ref(false);
const variants = ref([]);
const selectedVariant = ref(null);

const createForm = ref({
  title: "",
  author: "",
  genres: [],
});

const customGenre = ref("");
const customEditGenre = ref("");

onMounted(() => {
  novelStore.fetchNovels();
});

async function applyQuickSetup() {
  const primaryGenre = createForm.value.genres[0];
  if (!primaryGenre) return;
  try {
    quickSetupData.value = await presetStore.quickSetup(primaryGenre);
    showToast("已获取推荐配置", "success");
  } catch (error) {
    showToast("获取推荐配置失败", "error");
  }
}

async function generateVariants() {
  if (!createForm.value.title.trim()) {
    showToast("请先输入标题", "warning");
    return;
  }
  if (createForm.value.genres.length === 0) {
    showToast("请先选择类型", "warning");
    return;
  }
  variantLoading.value = true;
  variants.value = [];
  selectedVariant.value = null;
  try {
    const res = await axios.post("/generator/generate-variants", {
      title: createForm.value.title,
      genre: createForm.value.genres.join(","),
      description: "",
    });
    const data = res.data.data || res.data;
    variants.value = data.variants || [];
    if (variants.value.length === 0) {
      showToast("未生成变体方案，请重试", "warning");
    }
  } catch (e) {
    console.error("变体方案生成失败:", e);
    showToast("变体方案生成失败，请重试", "error");
  } finally {
    variantLoading.value = false;
  }
}

function selectVariant(v) {
  if (
    selectedVariant.value &&
    selectedVariant.value.variant_id === v.variant_id
  ) {
    selectedVariant.value = null;
  } else {
    selectedVariant.value = v;
  }
}

async function createNovel() {
  if (!createForm.value.title.trim()) {
    showToast("请输入标题", "warning");
    return;
  }

  if (createForm.value.genres.length === 0) {
    showToast("请至少选择一个类型", "warning");
    return;
  }

  try {
    const novelData = {
      ...createForm.value,
      genre: createForm.value.genres.join(","),
    };
    delete novelData.genres;

    if (quickSetupData.value) {
      novelData.writing_style = quickSetupData.value.recommended_writing_style;
      novelData.plot_structure =
        quickSetupData.value.recommended_plot_structure;
      novelData.thrill_density =
        quickSetupData.value.recommended_thrill_density;
      novelData.world_setting = quickSetupData.value.world_setting;
    }

    if (selectedVariant.value) {
      const sv = selectedVariant.value;
      novelData.writing_style = novelData.writing_style || sv.tone;
      novelData.description =
        (novelData.description || "") +
        `\n\n【创意方向】${sv.variant_name} | 核心概念：${sv.core_concept} | 核心冲突：${sv.main_conflict} | 主角类型：${sv.protagonist_type} | 故事走向：${sv.story_arc} | 开篇钩子：${sv.hook} | 独特卖点：${sv.unique_element}`;
    }

    await novelStore.createNovel(novelData);
    showCreateDialog.value = false;
    resetCreateForm();
    showToast("小说创建成功！", "success");
  } catch (error) {
    console.error("创建失败:", error);
    showToast(
      "创建失败: " + (error.response?.data?.detail || "请重试"),
      "error",
    );
  }
}

// 切换类型选择
function toggleGenre(genreValue) {
  const index = createForm.value.genres.indexOf(genreValue);
  if (index > -1) {
    createForm.value.genres.splice(index, 1); // 取消选择
  } else {
    createForm.value.genres.push(genreValue); // 添加选择
  }
}

// 添加自定义类型
function addCustomGenre() {
  const trimmed = customGenre.value.trim();
  if (!trimmed) return;

  // 检查是否已存在
  if (!createForm.value.genres.includes(trimmed)) {
    createForm.value.genres.push(trimmed);
  }

  customGenre.value = ""; // 清空输入
}

// 移除已选类型
function removeGenre(index) {
  createForm.value.genres.splice(index, 1);
}

// 编辑对话框类型操作
function toggleEditGenre(genreValue) {
  if (!currentNovel.value.genres) {
    currentNovel.value.genres = [];
  }
  const index = currentNovel.value.genres.indexOf(genreValue);
  if (index > -1) {
    currentNovel.value.genres.splice(index, 1);
  } else {
    currentNovel.value.genres.push(genreValue);
  }
}

function addCustomEditGenre() {
  const trimmed = customEditGenre.value.trim();
  if (!trimmed) return;

  if (!currentNovel.value.genres) {
    currentNovel.value.genres = [];
  }

  if (!currentNovel.value.genres.includes(trimmed)) {
    currentNovel.value.genres.push(trimmed);
  }

  customEditGenre.value = "";
}

function removeEditGenre(index) {
  if (currentNovel.value.genres) {
    currentNovel.value.genres.splice(index, 1);
  }
}

// 重置创建表单
function resetCreateForm() {
  createForm.value = {
    title: "",
    author: "",
    genres: [],
  };
  customGenre.value = "";
  quickSetupData.value = null;
  variants.value = [];
  selectedVariant.value = null;
  variantLoading.value = false;
}

function editNovel(novel) {
  currentNovel.value = { ...novel };
  // 将字符串类型转换为数组
  if (novel.genre && typeof novel.genre === "string") {
    currentNovel.value.genres = novel.genre
      .split(",")
      .map((g) => g.trim())
      .filter((g) => g);
  } else if (Array.isArray(novel.genre)) {
    currentNovel.value.genres = [...novel.genre];
  } else {
    currentNovel.value.genres = [];
  }
  showEditDialog.value = true;
}

async function updateNovel() {
  if (!currentNovel.value.title.trim()) {
    showToast("请输入标题", "warning");
    return;
  }

  if (!currentNovel.value.genres || currentNovel.value.genres.length === 0) {
    showToast("请至少选择一个类型", "warning");
    return;
  }

  try {
    const updateData = {
      ...currentNovel.value,
      genre: currentNovel.value.genres.join(","),
    };
    delete updateData.genres;

    await novelStore.updateNovel(currentNovel.value.id, updateData);
    showEditDialog.value = false;
    showToast("小说更新成功！", "success");
  } catch (error) {
    console.error("更新失败:", error);
    showToast(
      "更新失败: " + (error.response?.data?.detail || "请重试"),
      "error",
    );
  }
}

function viewNovel(novel) {
  router.push(`/novels/${novel.id}`);
}

function confirmDelete(novel) {
  deleteTarget.value = novel;
  showDeleteDialog.value = true;
}

async function deleteNovel() {
  if (!deleteTarget.value) return;

  try {
    await novelStore.deleteNovel(deleteTarget.value.id);
    showDeleteDialog.value = false;
    deleteTarget.value = null;
    showToast("小说已删除", "success");
  } catch (error) {
    console.error("删除失败:", error);
    showToast("删除失败，请重试", "error");
  }
}

function closeDialog() {
  showCreateDialog.value = false;
  showEditDialog.value = false;
  showDeleteDialog.value = false;
  customEditGenre.value = "";
  variants.value = [];
  selectedVariant.value = null;
  variantLoading.value = false;
}

function getGenreList(genreStr) {
  if (!genreStr) return [];
  return genreStr
    .split(",")
    .map((g) => g.trim())
    .filter((g) => g);
}
</script>

<style scoped>
.novels-page {
  animation: slideUp 0.6s ease-in;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 30px;
}

.loading-container {
  display: flex;
  justify-content: center;
  align-items: center;
  padding: 80px;
}

.empty-state {
  text-align: center;
  padding: 40px;
}

.novel-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 20px;
}

.novel-card {
  cursor: pointer;
  transition: all 0.3s;
  position: relative;
}

.novel-card:hover {
  transform: translateY(-5px);
  box-shadow:
    0 10px 30px rgba(194, 58, 43, 0.25),
    0 0 1px var(--gold-accent);
}

.novel-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 15px;
}

.genre-tags-display {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  flex: 1;
}

.genre-tag-small {
  padding: 2px 8px;
  background: var(--cinnabar-dark);
  color: var(--paper-light);
  border-radius: 3px;
  font-size: 11px;
}

.genre-tag {
  background: rgba(194, 58, 43, 0.2);
  color: var(--cinnabar);
  padding: 4px 12px;
  border-radius: 12px;
  font-size: 12px;
  border: 1px solid var(--border-gold);
}

.date {
  color: var(--ink-medium);
  font-size: 12px;
}

.card-actions {
  display: flex;
  gap: 10px;
  padding-top: 15px;
  border-top: 1px solid var(--border-ink);
}

.btn-small {
  flex: 1;
  padding: 8px 12px;
  background: var(--bg-tertiary);
  border: 1px solid var(--border-gold);
  color: var(--ink-light);
  border-radius: 4px;
  cursor: pointer;
  font-size: 13px;
  transition: all 0.3s;
}

.btn-small:hover {
  background: var(--cinnabar-dark);
  color: var(--paper-light);
  border-color: var(--cinnabar);
}

.btn-delete:hover {
  background: var(--cinnabar-dark);
  border-color: var(--cinnabar-glow);
}

.genre-selector {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.genre-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.genre-tag {
  padding: 6px 12px;
  background: var(--bg-tertiary);
  border: 1px solid var(--border-ink);
  color: var(--ink-light);
  border-radius: 4px;
  cursor: pointer;
  font-size: 13px;
  transition: all 0.3s;
  user-select: none;
}

.genre-tag:hover {
  border-color: var(--cinnabar);
  color: var(--paper-white);
}

.genre-tag.selected {
  background: var(--cinnabar-dark);
  border-color: var(--cinnabar);
  color: var(--paper-light);
}

.custom-genre-input {
  display: flex;
  align-items: center;
}

.selected-genres {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
  padding: 8px;
  background: var(--bg-tertiary);
  border-radius: 4px;
  min-height: 40px;
}

.selected-genres > span:first-child {
  color: var(--ink-medium);
  font-size: 13px;
}

.selected-tag {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 8px;
  background: var(--cinnabar-dark);
  color: var(--paper-light);
  border-radius: 3px;
  font-size: 12px;
}

.remove-btn {
  background: none;
  border: none;
  color: var(--paper-light);
  cursor: pointer;
  font-size: 16px;
  line-height: 1;
  padding: 0;
  width: 16px;
  height: 16px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  transition: background 0.2s;
}

.remove-btn:hover {
  background: rgba(0, 0, 0, 0.3);
}

.btn-quick-setup {
  padding: 4px 10px;
  background: rgba(212, 168, 67, 0.15);
  border: 1px solid var(--gold-accent);
  color: var(--gold-light);
  border-radius: 4px;
  cursor: pointer;
  font-size: 12px;
  transition: all 0.3s;
  white-space: nowrap;
}

.btn-quick-setup:hover {
  background: rgba(212, 168, 67, 0.25);
  box-shadow: 0 0 8px rgba(212, 168, 67, 0.2);
}

.quick-setup-preview {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
  padding: 8px 12px;
  background: rgba(212, 168, 67, 0.08);
  border: 1px solid var(--border-gold);
  border-radius: 4px;
  margin-top: 4px;
}

.qs-label {
  color: var(--gold-light);
  font-size: 12px;
  font-weight: 500;
}

.qs-item {
  padding: 2px 8px;
  background: rgba(212, 168, 67, 0.12);
  border-radius: 3px;
  font-size: 11px;
  color: var(--ink-light);
}

.form-group {
  margin-bottom: 20px;
}

.form-group label {
  display: block;
  color: var(--ink-light);
  margin-bottom: 8px;
  font-size: 14px;
  font-weight: 500;
  letter-spacing: 1px;
}

.input-gothic {
  width: 100%;
  padding: 12px;
  background: var(--bg-tertiary);
  border: 1px solid var(--border-gold);
  color: var(--paper-white);
  border-radius: 4px;
  font-size: 14px;
  transition: all 0.3s;
}

.input-gothic:focus {
  outline: none;
  border-color: var(--gold-accent);
  box-shadow: 0 0 0 3px rgba(212, 168, 67, 0.1);
}

.input-gothic::placeholder {
  color: var(--ink-medium);
}

select.input-gothic {
  cursor: pointer;
}

.btn-gothic {
  padding: 10px 20px;
  background: var(--cinnabar-dark);
  border: 1px solid var(--cinnabar);
  color: var(--paper-light);
  border-radius: 4px;
  cursor: pointer;
  font-size: 14px;
  transition: all 0.3s;
}

.btn-gothic:hover:not(:disabled) {
  background: var(--cinnabar);
  box-shadow: 0 5px 15px rgba(194, 58, 43, 0.35);
}

.btn-gothic:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.cinnabar-text {
  color: var(--cinnabar);
  letter-spacing: 1px;
}

.btn-variant-gen {
  width: 100%;
  margin-bottom: 12px;
  background: linear-gradient(
    135deg,
    rgba(220, 38, 38, 0.1),
    rgba(220, 38, 38, 0.05)
  );
}

.variant-cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 12px;
}

.variant-card {
  background: rgba(0, 0, 0, 0.3);
  border: 1px solid var(--ink-medium, #444);
  border-radius: 8px;
  padding: 14px;
  cursor: pointer;
  transition: all 0.2s ease;
  position: relative;
}

.variant-card:hover {
  border-color: var(--cinnabar, #dc2626);
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(220, 38, 38, 0.15);
}

.variant-card.selected {
  border-color: var(--cinnabar, #dc2626);
  background: rgba(220, 38, 38, 0.08);
  box-shadow: 0 0 0 1px var(--cinnabar, #dc2626);
}

.variant-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
}

.variant-name {
  font-weight: 700;
  font-size: 15px;
  color: var(--cinnabar, #dc2626);
}

.variant-tone {
  font-size: 12px;
  padding: 2px 8px;
  border-radius: 10px;
  background: rgba(220, 38, 38, 0.15);
  color: var(--cinnabar, #dc2626);
}

.variant-body p {
  margin: 4px 0;
  font-size: 13px;
  line-height: 1.5;
  color: var(--ink-light, #ccc);
}

.variant-concept {
  font-weight: 600;
  color: var(--ink-lighter, #eee) !important;
}

.variant-check {
  text-align: center;
  margin-top: 8px;
  font-weight: 700;
  color: var(--cinnabar, #dc2626);
}

.variant-hint {
  text-align: center;
  font-size: 13px;
  color: var(--ink-medium, #888);
  margin-top: 8px;
}
</style>
