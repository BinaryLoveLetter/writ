<template>
  <div class="characters-page">
    <div class="page-header">
      <button class="btn-back" @click="$router.back()">← 返回</button>
      <h2 class="title-gothic">👥 角色管理</h2>
      <button class="btn-gothic" @click="showCreateDialog = true">
        💀 创建新角色
      </button>
    </div>

    <div v-if="loading" class="loading-container">
      <div class="loading-gothic"></div>
    </div>
    
    <div v-else-if="characters.length === 0" class="empty-state gothic-card">
      <p style="text-align: center; color: var(--bone-dark); padding: 40px;">
        暂无角色，点击右上角按钮创建第一个角色... 💀
      </p>
    </div>
    
    <div v-else class="character-grid">
      <div 
        v-for="char in characters" 
        :key="char.id"
        class="character-card gothic-card"
      >
        <button class="delete-btn" @click="deleteCharacter(char)" title="删除角色">✕</button>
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

    <div v-if="showCreateDialog" class="modal-overlay" @click.self="showCreateDialog = false">
      <div class="modal-content gothic-card">
        <h3 style="color: var(--blood-crimson); margin-bottom: 20px;">创建新角色</h3>
        
        <div class="form-group">
          <label>姓名 *</label>
          <input v-model="newChar.name" class="input-gothic" placeholder="角色姓名" />
        </div>
        
        <div class="form-row">
          <div class="form-group">
            <label>角色类型</label>
            <select v-model="newChar.role" class="input-gothic">
              <option value="protagonist">主角</option>
              <option value="antagonist">反派</option>
              <option value="supporting">配角</option>
            </select>
          </div>
          
          <div class="form-group">
            <label>性别</label>
            <select v-model="newChar.gender" class="input-gothic">
              <option value="">未指定</option>
              <option value="男">男</option>
              <option value="女">女</option>
              <option value="其他">其他</option>
            </select>
          </div>
        </div>
        
        <div class="form-group">
          <label>年龄</label>
          <input v-model="newChar.age" class="input-gothic" placeholder="例如：25岁" />
        </div>
        
        <div class="form-group">
          <label>性格特点</label>
          <textarea v-model="newChar.personality" class="input-gothic" rows="3" 
                    placeholder="描述角色的性格特征..."></textarea>
        </div>
        
        <div class="form-group">
          <label>外貌描述</label>
          <textarea v-model="newChar.appearance" class="input-gothic" rows="2" 
                    placeholder="描述角色的外貌..."></textarea>
        </div>
        
        <div class="form-group">
          <label>背景故事</label>
          <textarea v-model="newChar.background" class="input-gothic" rows="3" 
                    placeholder="角色的过往经历..."></textarea>
        </div>
        
        <div class="form-group">
          <label>人际关系</label>
          <textarea v-model="newChar.relationships" class="input-gothic" rows="2" 
                    placeholder="格式：角色名:关系类型；例如：张三:朋友；李四:敌人"></textarea>
        </div>
        
        <div class="modal-actions">
          <button class="btn-gothic" @click="createCharacter">创建</button>
          <button class="btn-gothic" @click="showCreateDialog = false" 
                  style="border-color: var(--bone-dark);">
            取消
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, inject, computed } from 'vue'
import { useRoute } from 'vue-router'
import axios from 'axios'

const toast = inject('toast')
const route = useRoute()

const characters = ref([])
const loading = ref(false)
const showCreateDialog = ref(false)

const novelId = computed(() => route.query.novel_id || 'temp-novel-id')

const newChar = ref({
  name: '',
  role: 'supporting',
  gender: '',
  age: '',
  personality: '',
  appearance: '',
  background: '',
  relationships: ''
})

onMounted(() => {
  loadCharacters()
})

async function loadCharacters() {
  loading.value = true
  try {
    const params = {}
    if (novelId.value) {
      params.novel_id = novelId.value
    }
    
    const response = await axios.get('/api/characters/', { params })
    characters.value = response.data.data || response.data || []
  } catch (error) {
    console.error('加载失败:', error)
    if (toast) toast('加载角色列表失败', 'error')
  } finally {
    loading.value = false
  }
}

async function createCharacter() {
  if (!newChar.value.name) {
    if (toast) toast('请输入角色姓名', 'warning')
    return
  }
  
  try {
    await axios.post('/api/characters/', {
      ...newChar.value,
      novel_id: novelId.value
    })
    
    showCreateDialog.value = false
    resetForm()
    loadCharacters()
    
    if (toast) toast('角色创建成功！', 'success')
  } catch (error) {
    console.error('创建失败:', error)
    if (toast) toast('创建失败，请重试', 'error')
  }
}

async function deleteCharacter(char) {
  if (!confirm(`确定要删除角色「${char.name}」吗？`)) return
  
  try {
    await axios.delete(`/api/characters/${char.id}`)
    loadCharacters()
    if (toast) toast('角色已删除', 'success')
  } catch (error) {
    console.error('删除失败:', error)
    if (toast) toast('删除失败', 'error')
  }
}

function resetForm() {
  newChar.value = {
    name: '',
    role: 'supporting',
    gender: '',
    age: '',
    personality: '',
    appearance: '',
    background: '',
    relationships: ''
  }
}

function getRoleIcon(role) {
  const icons = {
    protagonist: '🦸',
    antagonist: '🦹',
    supporting: '👤'
  }
  return icons[role] || '👤'
}

function getRoleName(role) {
  const names = {
    protagonist: '主角',
    antagonist: '反派',
    supporting: '配角'
  }
  return names[role] || role
}
</script>

<style scoped>
.characters-page {
  animation: fadeIn 0.6s ease-in;
}

@keyframes fadeIn {
  from { opacity: 0; }
  to { opacity: 1; }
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
  border: 1px solid var(--border-blood, #333);
  color: var(--bone-gray, #999);
  padding: 6px 14px;
  border-radius: 4px;
  cursor: pointer;
  font-size: 13px;
  transition: all 0.2s;
  white-space: nowrap;
}

.btn-back:hover {
  border-color: var(--blood-crimson, #8b0000);
  color: var(--blood-crimson, #8b0000);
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

.delete-btn {
  position: absolute;
  top: 10px;
  right: 10px;
  background: none;
  border: none;
  color: #555;
  font-size: 18px;
  cursor: pointer;
  padding: 4px 8px;
  border-radius: 4px;
  transition: all 0.2s;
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
  border: 3px solid var(--border-blood);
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
  border-color: var(--blood-crimson);
  background: linear-gradient(135deg, rgba(139, 0, 0, 0.3), var(--bg-tertiary));
}

.character-card h3 {
  color: var(--bone-white);
  margin-bottom: 8px;
  font-size: 20px;
}

.character-role {
  color: var(--blood-crimson);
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
  color: var(--bone-gray);
}

.character-personality {
  color: var(--bone-dark);
  font-size: 13px;
  line-height: 1.5;
  margin-top: 10px;
}

.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.85);
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 1000;
  backdrop-filter: blur(5px);
}

.modal-content {
  max-width: 600px;
  width: 90%;
  max-height: 90vh;
  overflow-y: auto;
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
  color: var(--bone-gray);
  margin-bottom: 8px;
  font-size: 14px;
}

textarea.input-gothic {
  resize: vertical;
  min-height: 60px;
}

.modal-actions {
  display: flex;
  gap: 10px;
  justify-content: flex-end;
  margin-top: 30px;
  padding-top: 20px;
  border-top: 1px solid var(--border-shadow);
}

@media (max-width: 768px) {
  .form-row {
    grid-template-columns: 1fr;
  }
}
</style>
