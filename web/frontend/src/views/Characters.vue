<template>
  <div class="characters-page">
    <div class="page-header">
      <button class="btn-back" @click="$router.back()" aria-label="返回">← 返回</button>
      <h2 class="title-gothic">👥 角色管理</h2>
      <button class="btn-gothic" @click="openCreateDialog" aria-label="创建新角色">
        💀 创建新角色
      </button>
    </div>

    <div v-if="characterStore.loading" class="loading-container">
      <div class="loading-gothic"></div>
    </div>
    
    <EmptyState v-else-if="characterStore.characters.length === 0"
      icon="👥"
      title="暂无角色"
      description="点击右上角按钮创建第一个角色..."
      action-text="💀 创建新角色"
      @action="openCreateDialog"
    />
    
    <div v-else class="character-grid">
      <div 
        v-for="char in characterStore.characters" 
        :key="char.id"
        class="character-card gothic-card"
      >
        <div class="card-actions">
          <button class="edit-btn" @click="openEditDialog(char)" aria-label="编辑角色">✎</button>
          <button class="delete-btn" @click="deleteCharacter(char)" aria-label="删除角色">✕</button>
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
        <p class="character-personality" v-if="char.personality">
          {{ char.personality.substring(0, 50) }}{{ char.personality.length > 50 ? '...' : '' }}
        </p>
      </div>
    </div>

    <GothicModal v-model="showDialog" :title="isEditing ? '编辑角色' : '创建新角色'">
      <div class="form-group">
        <label>姓名 *</label>
        <input v-model="formData.name" class="input-gothic" placeholder="角色姓名" />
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
        <input v-model="formData.age" class="input-gothic" placeholder="例如：25岁" />
      </div>
      
      <div class="form-group">
        <label>性格特点</label>
        <textarea v-model="formData.personality" class="input-gothic" rows="3" 
                  placeholder="描述角色的性格特征..."></textarea>
      </div>
      
      <div class="form-group">
        <label>外貌描述</label>
        <textarea v-model="formData.appearance" class="input-gothic" rows="2" 
                  placeholder="描述角色的外貌..."></textarea>
      </div>
      
      <div class="form-group">
        <label>背景故事</label>
        <textarea v-model="formData.background" class="input-gothic" rows="3" 
                  placeholder="角色的过往经历..."></textarea>
      </div>
      
      <div class="form-group">
        <label>人际关系</label>
        <textarea v-model="formData.relationships" class="input-gothic" rows="2" 
                  placeholder="格式：角色名:关系类型；例如：张三:朋友；李四:敌人"></textarea>
      </div>
      
      <template #footer>
        <button class="btn-gothic" @click="isEditing ? updateCharacter() : createCharacter()" aria-label="保存">
          {{ isEditing ? '保存' : '创建' }}
        </button>
        <button class="btn-gothic" @click="showDialog = false" 
                style="border-color: var(--ink-medium);" aria-label="取消">
          取消
        </button>
      </template>
    </GothicModal>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { useRoute } from 'vue-router'
import { useCharacterStore } from '../stores/character'
import { useToastStore } from '../stores/toast'
import EmptyState from '../components/EmptyState.vue'
import GothicModal from '../components/GothicModal.vue'

const route = useRoute()
const characterStore = useCharacterStore()
const toastStore = useToastStore()

const showDialog = ref(false)
const isEditing = ref(false)
const editingId = ref(null)

const novelId = computed(() => route.query.novel_id || '')

const defaultForm = {
  name: '',
  role: 'supporting',
  gender: '',
  age: '',
  personality: '',
  appearance: '',
  background: '',
  relationships: ''
}

const formData = ref({ ...defaultForm })

onMounted(() => {
  if (novelId.value) {
    characterStore.fetchCharacters(novelId.value)
  }
})

function openCreateDialog() {
  isEditing.value = false
  editingId.value = null
  formData.value = { ...defaultForm }
  showDialog.value = true
}

function openEditDialog(char) {
  isEditing.value = true
  editingId.value = char.id
  formData.value = {
    name: char.name || '',
    role: char.role || 'supporting',
    gender: char.gender || '',
    age: char.age || '',
    personality: char.personality || '',
    appearance: char.appearance || '',
    background: char.background || '',
    relationships: char.relationships || ''
  }
  showDialog.value = true
}

async function createCharacter() {
  if (!formData.value.name) {
    toastStore.warning('请输入角色姓名')
    return
  }
  try {
    await characterStore.createCharacter(novelId.value, formData.value)
    showDialog.value = false
    toastStore.success('角色创建成功！')
  } catch (error) {
    toastStore.error('创建失败，请重试')
  }
}

async function updateCharacter() {
  if (!formData.value.name) {
    toastStore.warning('请输入角色姓名')
    return
  }
  try {
    await characterStore.updateCharacter(editingId.value, formData.value)
    showDialog.value = false
    toastStore.success('角色已更新')
  } catch (error) {
    toastStore.error('更新失败，请重试')
  }
}

async function deleteCharacter(char) {
  if (!confirm(`确定要删除角色「${char.name}」吗？`)) return
  try {
    await characterStore.deleteCharacter(char.id, novelId.value)
    toastStore.success('角色已删除')
  } catch (error) {
    toastStore.error('删除失败')
  }
}

function getRoleIcon(role) {
  const icons = { protagonist: '🦸', antagonist: '🦹', supporting: '👤' }
  return icons[role] || '👤'
}

function getRoleName(role) {
  const names = { protagonist: '主角', antagonist: '反派', supporting: '配角' }
  return names[role] || role
}
</script>

<style scoped>
.characters-page {
  animation: fadeIn 0.6s ease-in;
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

.edit-btn, .delete-btn {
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
  background: linear-gradient(135deg, rgba(212, 175, 55, 0.2), var(--bg-tertiary));
}

.character-avatar.antagonist {
  border-color: var(--cinnabar);
  background: linear-gradient(135deg, rgba(184, 50, 40, 0.3), var(--bg-tertiary));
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
</style>
