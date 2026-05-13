<template>
  <div class="characters-page" data-testid="characters-page">
    <div class="page-header">
      <button class="btn-back" aria-label="返回" @click="$router.back()">
        ← 返回
      </button>
      <h2 class="title-gothic">👥 角色管理</h2>
      <div v-if="!route.query.novel_id" class="novel-selector">
        <select
          v-model="selectedNovelId"
          class="input-gothic novel-select"
          aria-label="选择小说"
        >
          <option value="">-- 选择小说 --</option>
          <option
            v-for="novel in novelStore.novels"
            :key="novel.id"
            :value="novel.id"
          >
            {{ novel.title }}
          </option>
        </select>
      </div>
      <template v-if="novelId">
        <button
          class="btn-gothic"
          aria-label="创建新角色"
          @click="openCreateDialog"
        >
          💀 创建新角色
        </button>
        <button
          class="btn-gothic"
          aria-label="从模板创建"
          @click="openTemplateDialog"
        >
          📋 从模板创建
        </button>
        <button
          class="btn-gothic"
          aria-label="批量创建"
          style="border-color: #9c27b0"
          @click="batchCreateCharacters"
        >
          📦 批量创建
        </button>
        <button
          class="btn-gothic"
          aria-label="角色关系图"
          @click="showRelationshipGraph = true"
        >
          🔗 关系图
        </button>
      </template>
    </div>

    <div v-if="!novelId" class="no-novel-hint gothic-card">
      <p>请先选择一部小说来管理角色</p>
    </div>

    <div v-if="characterStore.loading" class="loading-container">
      <div class="loading-gothic"></div>
    </div>

    <EmptyState
      v-else-if="characterStore.characters.length === 0"
      icon="👥"
      title="暂无角色"
      description="点击右上角按钮创建第一个角色..."
      action-text="💀 创建新角色"
      @action="openCreateDialog"
    />

    <div v-else class="character-grid" data-testid="character-grid">
      <div
        v-for="char in characterStore.characters"
        :key="char.id"
        class="character-card gothic-card"
        data-testid="character-card"
      >
        <div class="card-actions">
          <button
            class="edit-btn"
            aria-label="编辑角色"
            @click="openEditDialog(char)"
          >
            ✎
          </button>
          <button
            class="delete-btn"
            aria-label="删除角色"
            @click="deleteCharacter(char)"
          >
            ✕
          </button>
        </div>
        <div class="character-avatar" :class="char.role">
          {{ getRoleIcon(char.role) }}
        </div>
        <h3>{{ char.name }}</h3>
        <p class="character-role">{{ getRoleName(char.role) }}</p>
        <div class="character-info">
          <span v-if="char.gender">⚧ {{ char.gender }}</span>
          <span v-if="char.age">🎂 {{ char.age }}</span>
        </div>
        <p v-if="char.personality" class="character-personality">
          {{ char.personality.substring(0, 50)
          }}{{ char.personality.length > 50 ? "..." : "" }}
        </p>
      </div>
    </div>

    <CharacterStatusCards :novel-id="novelId" />
    <CharacterIssuesPanel :novel-id="novelId" />

    <GothicModal
      v-model="showDialog"
      :title="isEditing ? '编辑角色' : '创建新角色'"
    >
      <div class="form-group">
        <label>姓名 *</label>
        <input
          v-model="formData.name"
          class="input-gothic"
          placeholder="角色姓名"
        />
      </div>

      <div class="form-row">
        <div class="form-group">
          <label>角色类型</label>
          <select v-model="formData.role" class="input-gothic">
            <option value="protagonist">主角</option>
            <option value="antagonist">反派</option>
            <option value="supporting">配角</option>
          </select>
        </div>

        <div class="form-group">
          <label>性别</label>
          <select v-model="formData.gender" class="input-gothic">
            <option value="">未指定</option>
            <option value="男">男</option>
            <option value="女">女</option>
            <option value="其他">其他</option>
          </select>
        </div>
      </div>

      <div class="form-group">
        <label>年龄</label>
        <input
          v-model="formData.age"
          class="input-gothic"
          placeholder="例如：25岁"
        />
      </div>

      <div class="form-group">
        <label>性格特点</label>
        <textarea
          v-model="formData.personality"
          class="input-gothic"
          rows="3"
          placeholder="描述角色的性格特征..."
        ></textarea>
      </div>

      <div class="form-group">
        <label>外貌描述</label>
        <textarea
          v-model="formData.appearance"
          class="input-gothic"
          rows="2"
          placeholder="描述角色的外貌..."
        ></textarea>
      </div>

      <div class="form-group">
        <label>背景故事</label>
        <textarea
          v-model="formData.background"
          class="input-gothic"
          rows="3"
          placeholder="角色的过往经历..."
        ></textarea>
      </div>

      <div class="form-group">
        <label>人际关系</label>
        <textarea
          v-model="formData.relationships"
          class="input-gothic"
          rows="2"
          placeholder="格式：角色名:关系类型；例如：张三:朋友；李四:敌人"
        ></textarea>
      </div>

      <template #footer>
        <button
          class="btn-gothic"
          aria-label="保存"
          @click="isEditing ? updateCharacter() : createCharacter()"
        >
          {{ isEditing ? "保存" : "创建" }}
        </button>
        <button
          class="btn-gothic"
          style="border-color: var(--ink-medium)"
          aria-label="取消"
          @click="showDialog = false"
        >
          取消
        </button>
      </template>
    </GothicModal>

    <div
      v-if="showTemplateDialog"
      class="modal-overlay"
      @click.self="showTemplateDialog = false"
    >
      <div
        class="modal-content gothic-card"
        role="dialog"
        aria-modal="true"
        aria-label="从模板创建角色"
      >
        <div class="modal-header">
          <h3>📋 从模板创建角色</h3>
          <button
            class="close-btn"
            aria-label="关闭"
            @click="showTemplateDialog = false"
          >
            ×
          </button>
        </div>
        <div class="form-group">
          <label>角色名称</label>
          <input
            v-model="templateChar.name"
            class="input-gothic"
            placeholder="输入角色名称"
          />
        </div>
        <div class="form-group">
          <label>选择模板</label>
          <div class="template-grid">
            <div
              v-for="tpl in characterTemplates"
              :key="tpl.key"
              class="template-card"
              :class="{ active: templateChar.template_key === tpl.key }"
              @click="templateChar.template_key = tpl.key"
            >
              <div class="tpl-role">
                {{
                  tpl.role === "protagonist"
                    ? "🦸"
                    : tpl.role === "antagonist"
                      ? "🦹"
                      : tpl.role === "mentor"
                        ? "🧙"
                        : "🧑‍🤝‍🧑"
                }}
              </div>
              <div class="tpl-label">{{ tpl.label }}</div>
            </div>
          </div>
        </div>
        <div class="modal-footer">
          <button
            class="btn-gothic"
            aria-label="取消"
            @click="showTemplateDialog = false"
          >
            取消
          </button>
          <button
            class="btn-gothic btn-primary"
            :disabled="!templateChar.template_key || !templateChar.name"
            aria-label="创建"
            @click="createFromTemplate"
          >
            📋 创建
          </button>
        </div>
      </div>
    </div>

    <div
      v-if="showRelationshipGraph"
      class="modal-overlay"
      @click.self="showRelationshipGraph = false"
    >
      <div
        class="modal-content gothic-card wide"
        role="dialog"
        aria-modal="true"
        aria-label="角色关系图"
      >
        <div class="modal-header">
          <h3>🔗 角色关系图</h3>
          <button
            class="close-btn"
            aria-label="关闭"
            @click="showRelationshipGraph = false"
          >
            ×
          </button>
        </div>
        <div v-if="relNodes.length === 0" class="empty-hint">
          <p>
            暂无角色关系数据。在角色编辑中添加「关系」字段（格式：角色名:关系类型;角色名:关系类型）
          </p>
        </div>
        <div v-else class="relationship-graph">
          <div class="graph-nodes">
            <div
              v-for="node in relNodes"
              :key="node.id"
              class="graph-node"
              :class="node.role"
            >
              <span class="node-icon">{{
                node.role === "protagonist"
                  ? "🦸"
                  : node.role === "antagonist"
                    ? "🦹"
                    : "👤"
              }}</span>
              <span class="node-name">{{ node.name }}</span>
            </div>
          </div>
          <div v-if="relLinks.length > 0" class="graph-links">
            <h4>关系连线</h4>
            <div v-for="(link, idx) in relLinks" :key="idx" class="graph-link">
              <span class="link-source">{{ getNodeName(link.source) }}</span>
              <span class="link-type">{{ link.type }}</span>
              <span class="link-target">{{ getNodeName(link.target) }}</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, computed, watch } from "vue";
import { useRoute } from "vue-router";
import axios from "../utils/axios";
import { useCharacterStore } from "../stores/character";
import { showToast } from "../utils/toast";
import { useConfirm } from "../composables/useConfirm";
import { usePresetStore } from "../stores/preset";
import { useNovelStore } from "../stores/novel";
import EmptyState from "../components/EmptyState.vue";
import CharacterStatusCards from "../components/CharacterStatusCards.vue";
import CharacterIssuesPanel from "../components/CharacterIssuesPanel.vue";
import GothicModal from "../components/GothicModal.vue";

const route = useRoute();
const characterStore = useCharacterStore();
const presetStore = usePresetStore();
const novelStore = useNovelStore();
const { confirm } = useConfirm();

const showDialog = ref(false);
const showTemplateDialog = ref(false);
const showRelationshipGraph = ref(false);
const characterTemplates = ref([]);
const templateChar = ref({ name: "", template_key: "" });
const relNodes = ref([]);
const relLinks = ref([]);
const isEditing = ref(false);
const editingId = ref(null);

const novelId = computed(
  () => route.query.novel_id || selectedNovelId.value || "",
);

const defaultForm = {
  name: "",
  role: "supporting",
  gender: "",
  age: "",
  personality: "",
  appearance: "",
  background: "",
  relationships: "",
};

const formData = ref({ ...defaultForm });
const selectedNovelId = ref("");

onMounted(() => {
  novelStore.fetchNovels();
  if (novelId.value) {
    characterStore.fetchCharacters(novelId.value);
  }
});

watch(novelId, (newVal) => {
  if (newVal) {
    characterStore.fetchCharacters(newVal);
  }
});

function openCreateDialog() {
  isEditing.value = false;
  editingId.value = null;
  formData.value = { ...defaultForm };
  showDialog.value = true;
}

async function openTemplateDialog() {
  showTemplateDialog.value = true;
  templateChar.value = { name: "", template_key: "" };
  if (characterTemplates.value.length > 0) return;

  const presets = presetStore.characterTemplates;
  if (presets && Object.keys(presets).length > 0) {
    characterTemplates.value = Object.entries(presets).map(([key, val]) => ({
      key,
      label: val.label || key,
      role: val.role || "supporting",
    }));
    return;
  }

  try {
    const res = await axios.get("/characters/templates/list");
    characterTemplates.value = res.data.data || [];
  } catch (error) {
    showToast("加载模板失败", "error");
  }
}

async function createFromTemplate() {
  if (!templateChar.value.name || !templateChar.value.template_key) return;
  try {
    await axios.post("/characters/from-template", {
      novel_id: novelId.value,
      template_key: templateChar.value.template_key,
      name: templateChar.value.name,
    });
    showToast("角色创建成功", "success");
    showTemplateDialog.value = false;
    characterStore.fetchCharacters(novelId.value);
  } catch (error) {
    showToast(
      "创建失败: " + (error.response?.data?.detail || "未知错误"),
      "error",
    );
  }
}

async function batchCreateCharacters() {
  const input = prompt(
    "批量创建角色，每行一个名字（格式：名字,类型 如：李明,配角）",
  );
  if (!input || !input.trim()) return;
  const lines = input
    .trim()
    .split("\n")
    .filter((l) => l.trim());
  if (lines.length === 0) return;
  const characters = lines.map((line) => {
    const parts = line.split(",").map((s) => s.trim());
    return {
      name: parts[0],
      role_type: parts[1] || "supporting",
      novel_id: novelId.value,
    };
  });
  try {
    const res = await axios.post("/characters/batch", {
      characters,
      novel_id: novelId.value,
    });
    if (res.data.success) {
      showToast(`成功创建 ${characters.length} 个角色`, "success");
      characterStore.fetchCharacters(novelId.value);
    }
  } catch (error) {
    showToast(
      "批量创建失败: " + (error.response?.data?.detail || "未知错误"),
      "error",
    );
  }
}

async function loadRelationships() {
  try {
    const res = await axios.get(`/characters/relationships/${novelId.value}`);
    const data = res.data.data || res.data;
    relNodes.value = data.nodes || [];
    relLinks.value = data.links || [];
  } catch (error) {
    console.error("加载关系图失败:", error);
  }
}

function getNodeName(nodeId) {
  const node = relNodes.value.find((n) => n.id === nodeId);
  return node ? node.name : "未知";
}

watch(showRelationshipGraph, (val) => {
  if (val) loadRelationships();
});

function openEditDialog(char) {
  isEditing.value = true;
  editingId.value = char.id;
  formData.value = {
    name: char.name || "",
    role: char.role || "supporting",
    gender: char.gender || "",
    age: char.age || "",
    personality: char.personality || "",
    appearance: char.appearance || "",
    background: char.background || "",
    relationships: char.relationships || "",
  };
  showDialog.value = true;
}

async function createCharacter() {
  if (!formData.value.name) {
    showToast("请输入角色姓名", "warning");
    return;
  }
  try {
    await characterStore.createCharacter(novelId.value, formData.value);
    showDialog.value = false;
    showToast("角色创建成功！", "success");
  } catch (error) {
    showToast(
      "创建失败: " +
        (error.response?.data?.detail || error.message || "请重试"),
      "error",
    );
  }
}

async function updateCharacter() {
  if (!formData.value.name) {
    showToast("请输入角色姓名", "warning");
    return;
  }
  try {
    await characterStore.updateCharacter(editingId.value, formData.value);
    showDialog.value = false;
    showToast("角色已更新", "success");
  } catch (error) {
    showToast("更新失败，请重试", "error");
  }
}

async function deleteCharacter(char) {
  const ok = await confirm(`确定要删除角色「${char.name}」吗？`, {
    title: "删除角色",
    type: "danger",
  });
  if (!ok) return;
  try {
    await characterStore.deleteCharacter(char.id, novelId.value);
    showToast("角色已删除", "success");
  } catch (error) {
    showToast("删除失败", "error");
  }
}

function getRoleIcon(role) {
  const icons = { protagonist: "🦸", antagonist: "🦹", supporting: "👤" };
  return icons[role] || "👤";
}

function getRoleName(role) {
  const names = { protagonist: "主角", antagonist: "反派", supporting: "配角" };
  return names[role] || role;
}
</script>

<style scoped>
.characters-page {
  animation: fadeIn 0.6s ease-in;
}

.novel-selector {
  flex: 0 0 auto;
}

.novel-select {
  width: 200px;
  padding: 8px 12px;
  font-size: 13px;
}

.no-novel-hint {
  text-align: center;
  padding: 60px 20px;
  color: var(--ink-light);
  font-size: 15px;
  letter-spacing: 1px;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 30px;
  gap: 12px;
}

.btn-back {
  background: none;
  border: 1px solid var(--border-cinnabar, #333);
  color: var(--ink-light, #999);
  padding: 6px 14px;
  border-radius: 4px;
  cursor: pointer;
  font-size: 13px;
  transition: all 0.2s;
  white-space: nowrap;
}

.btn-back:hover {
  border-color: var(--cinnabar, #8b0000);
  color: var(--cinnabar, #8b0000);
}

.loading-container {
  display: flex;
  justify-content: center;
  padding: 60px;
}

.character-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 20px;
}

.character-card {
  text-align: center;
  transition: all 0.4s cubic-bezier(0.175, 0.885, 0.32, 1.275);
  position: relative;
}

.card-actions {
  position: absolute;
  top: 10px;
  right: 10px;
  display: flex;
  gap: 4px;
}

.edit-btn,
.delete-btn {
  background: none;
  border: none;
  color: #555;
  font-size: 16px;
  cursor: pointer;
  padding: 4px 8px;
  border-radius: 4px;
  transition: all 0.2s;
}

.edit-btn:hover {
  color: var(--gold-accent);
  background: rgba(212, 175, 55, 0.1);
}

.delete-btn:hover {
  color: #ff4444;
  background: rgba(255, 0, 0, 0.1);
}

.character-avatar {
  width: 80px;
  height: 80px;
  margin: 0 auto 15px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 40px;
  border: 3px solid var(--border-cinnabar);
  background: var(--bg-tertiary);
  transition: all 0.3s;
}

.character-card:hover .character-avatar {
  transform: scale(1.1) rotate(10deg);
  box-shadow: 0 0 20px rgba(220, 20, 60, 0.4);
}

.character-avatar.protagonist {
  border-color: var(--gold-accent);
  background: linear-gradient(
    135deg,
    rgba(212, 175, 55, 0.2),
    var(--bg-tertiary)
  );
}

.character-avatar.antagonist {
  border-color: var(--cinnabar);
  background: linear-gradient(
    135deg,
    rgba(184, 50, 40, 0.3),
    var(--bg-tertiary)
  );
}

.character-card h3 {
  color: var(--paper-white);
  margin-bottom: 8px;
  font-size: 20px;
}

.character-role {
  color: var(--cinnabar);
  font-size: 14px;
  margin-bottom: 10px;
  text-transform: uppercase;
  letter-spacing: 1px;
}

.character-info {
  display: flex;
  justify-content: center;
  gap: 15px;
  margin-bottom: 10px;
  font-size: 13px;
  color: var(--ink-light);
}

.character-personality {
  color: var(--ink-medium);
  font-size: 13px;
  line-height: 1.5;
  margin-top: 10px;
}

.form-group {
  margin-bottom: 20px;
}

.form-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 15px;
}

.form-group label {
  display: block;
  color: var(--ink-light);
  margin-bottom: 8px;
  font-size: 14px;
}

textarea.input-gothic {
  resize: vertical;
  min-height: 60px;
}

@media (max-width: 768px) {
  .form-row {
    grid-template-columns: 1fr;
  }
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
.modal-content.wide {
  max-width: 700px;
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
}
.modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  margin-top: 20px;
  padding-top: 12px;
  border-top: 1px solid var(--border-ink);
}

.template-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 10px;
}
.template-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 14px 8px;
  background: var(--bg-dark);
  border: 2px solid var(--border-gold);
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.3s;
  text-align: center;
}
.template-card:hover {
  border-color: var(--gold-accent);
  transform: translateY(-2px);
}
.template-card.active {
  border-color: var(--cinnabar);
  background: rgba(194, 58, 43, 0.12);
}
.tpl-role {
  font-size: 28px;
  margin-bottom: 6px;
}
.tpl-label {
  color: var(--paper-white);
  font-size: 13px;
  font-weight: 600;
}

.relationship-graph {
  padding: 10px;
}
.graph-nodes {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-bottom: 20px;
}
.graph-node {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 14px;
  background: rgba(0, 0, 0, 0.2);
  border: 1px solid var(--border-gold);
  border-radius: 20px;
  font-size: 13px;
}
.graph-node.protagonist {
  border-color: var(--gold-accent);
}
.graph-node.antagonist {
  border-color: var(--cinnabar);
}
.node-icon {
  font-size: 18px;
}
.node-name {
  color: var(--paper-white);
  font-weight: 600;
}

.graph-links h4 {
  color: var(--gold-accent);
  margin: 0 0 10px 0;
  font-size: 14px;
}
.graph-link {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 6px 10px;
  background: rgba(0, 0, 0, 0.15);
  border-radius: 4px;
  margin-bottom: 6px;
  font-size: 13px;
}
.link-source,
.link-target {
  color: var(--paper-white);
  font-weight: 600;
}
.link-type {
  color: var(--gold-light);
  padding: 1px 8px;
  background: rgba(212, 168, 67, 0.1);
  border-radius: 10px;
  font-size: 12px;
}
.empty-hint {
  color: var(--ink-light);
  text-align: center;
  padding: 30px;
  font-size: 14px;
}
</style>
