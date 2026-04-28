<template>
  <div class="custom-api-page">
    <h2 class="title-gothic">⚙️ 自定义API配置</h2>
    
    <div class="api-config-container">
      <!-- API配置表单 -->
      <div class="config-form gothic-card">
        <div class="form-header">
          <h3 class="cinnabar-text" style="margin: 0;">🔧 API连接配置</h3>
          <a href="https://help.minimaxi.com/" target="_blank" class="help-link">
            ❓ 如何获取API密钥？
          </a>
        </div>
        
        <div class="form-group">
          <label>API URL *</label>
          <input 
            v-model="config.base_url" 
            @input="autoDetectProvider"
            class="input-gothic" 
            placeholder="例如: https://api.minimax.chat/v1"
          />
          <p class="hint">支持OpenAI兼容的API端点</p>
        </div>
        
        <div class="form-group">
          <label>API Key *</label>
          <div class="input-with-toggle">
            <input 
              v-model="config.api_key" 
              :type="showKey ? 'text' : 'password'"
              class="input-gothic" 
              placeholder="输入您的API密钥"
            />
            <button class="toggle-btn" @click="showKey = !showKey">
              {{ showKey ? '🙈' : '👁️' }}
            </button>
          </div>
        </div>
        
        <div class="form-group">
          <label>识别的提供商</label>
          <div class="provider-badge" :class="detectedProvider">
            {{ getProviderName(detectedProvider) }}
          </div>
        </div>
        
        <div class="form-group" v-if="testResult.provider">
          <label>可用模型</label>
          <div class="model-list">
            <span 
              v-for="model in testResult.available_models" 
              :key="model"
              class="model-tag"
              @click="selectModel(model)"
            >
              {{ model }}
            </span>
          </div>
        </div>
        
        <div class="form-group">
          <label>选择模型</label>
          <select v-model="config.model" class="input-gothic">
            <option value="">自动选择</option>
            <option v-for="model in testResult.available_models" :key="model" :value="model">
              {{ model }}
            </option>
          </select>
        </div>
        
        <div class="form-actions">
          <button 
            class="btn-gothic" 
            @click="testConnection"
            :disabled="testing"
          >
            {{ testing ? '🔄 测试中...' : '🧪 测试连接' }}
          </button>
          
          <button 
            class="btn-gothic" 
            @click="saveConfig"
            :disabled="!testResult.success"
            style="background: var(--toxic-green); border-color: var(--decay-green);"
          >
            💾 保存配置
          </button>
        </div>
        
        <!-- 测试结果 -->
        <div v-if="testResult.message" class="test-result" :class="{ success: testResult.success, error: !testResult.success }">
          <p>{{ testResult.message }}</p>
        </div>
      </div>
      
      <!-- 支持的提供商列表 -->
      <div class="providers-list gothic-card">
        <h3 class="cinnabar-text" style="margin-bottom: 20px;">📋 支持的提供商</h3>
        
        <div v-if="loadingProviders" class="loading-small">
          <div class="loading-gothic"></div>
        </div>
        
        <div v-else class="provider-grid">
          <div 
            v-for="provider in providers" 
            :key="provider.id"
            class="provider-item"
            @click="quickFill(provider)"
          >
            <div class="provider-icon">{{ getProviderIcon(provider.id) }}</div>
            <div class="provider-info">
              <h4>{{ provider.name }}</h4>
              <p class="provider-url">{{ provider.url || '自定义URL' }}</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, inject } from 'vue'
import axios from 'axios'

const toast = inject('toast')

const config = ref({
  base_url: '',
  api_key: '',
  model: ''
})

const showKey = ref(false)
const testing = ref(false)
const loadingProviders = ref(false)
const detectedProvider = ref('unknown')
const testResult = ref({
  success: false,
  message: '',
  provider: null,
  available_models: []
})

const providers = ref([])

onMounted(() => {
  loadProviders()
})

async function loadProviders() {
  loadingProviders.value = true
  try {
    const response = await axios.get('/api/custom-api/providers')
    providers.value = response.data.data
  } catch (error) {
    console.error('加载提供商列表失败:', error)
  } finally {
    loadingProviders.value = false
  }
}

function autoDetectProvider() {
  if (!config.value.base_url) {
    detectedProvider.value = 'unknown'
    return
  }
  
  // 简单的URL匹配
  const url = config.value.base_url.toLowerCase()
  
  if (url.includes('openai.com')) {
    detectedProvider.value = 'openai'
  } else if (url.includes('anthropic.com')) {
    detectedProvider.value = 'anthropic'
  } else if (url.includes('deepseek.com')) {
    detectedProvider.value = 'deepseek'
  } else if (url.includes('minimax.chat') || url.includes('minimaxi.com')) {
    detectedProvider.value = 'minimax'
  } else if (url.includes('aliyuncs.com') || url.includes('dashscope')) {
    detectedProvider.value = 'dashscope'
  } else if (url.includes('siliconflow.cn')) {
    detectedProvider.value = 'siliconflow'
  } else if (url.includes('bigmodel.cn')) {
    detectedProvider.value = 'zhipu'
  } else if (url.includes('moonshot.cn')) {
    detectedProvider.value = 'moonshot'
  } else {
    detectedProvider.value = 'custom'
  }
}

async function testConnection() {
  if (!config.value.base_url || !config.value.api_key) {
    if (toast) toast('请填写API URL和API Key', 'warning')
    return
  }
  
  testing.value = true
  testResult.value = { success: false, message: '', provider: null, available_models: [] }
  
  try {
    const response = await axios.post('/api/custom-api/test-connection', {
      api_key: config.value.api_key,
      base_url: config.value.base_url,
      model: config.value.model || undefined
    })
    
    testResult.value = response.data
    
    if (response.data.success) {
      if (toast) toast('连接测试成功！', 'success')
    } else {
      if (toast) toast(response.data.message, 'error')
    }
  } catch (error) {
    console.error('测试失败:', error)
    testResult.value = {
      success: false,
      message: '❌ 测试请求失败，请检查网络',
      provider: null,
      available_models: []
    }
    if (toast) toast('测试失败', 'error')
  } finally {
    testing.value = false
  }
}

async function saveConfig() {
  if (!testResult.value.success) {
    if (toast) toast('请先通过连接测试', 'warning')
    return
  }
  
  try {
    // 保存到后端
    await axios.post('/api/custom-api/save-config', {
      api_key: config.value.api_key,
      base_url: config.value.base_url,
      model: config.value.model,
      provider: testResult.value.provider
    })
    
    // 同时保存到localStorage作为备份
    localStorage.setItem('custom_api_config', JSON.stringify(config.value))
    
    if (toast) toast('配置已保存！重启后生效', 'success')
  } catch (error) {
    console.error('保存失败:', error)
    if (toast) toast('保存失败', 'error')
  }
}

function selectModel(model) {
  config.value.model = model
}

function quickFill(provider) {
  config.value.base_url = provider.url
  config.value.model = ''
  autoDetectProvider()
  if (toast) toast(`已填充 ${provider.name} 的配置`, 'info')
}

function getProviderName(id) {
  const names = {
    openai: 'OpenAI',
    anthropic: 'Anthropic Claude',
    deepseek: 'DeepSeek',
    minimax: 'MiniMax',
    dashscope: '阿里云通义千问',
    siliconflow: 'SiliconFlow',
    zhipu: '智谱AI',
    moonshot: '月之暗面',
    custom: '自定义',
    unknown: '未识别'
  }
  return names[id] || id
}

function getProviderIcon(id) {
  const icons = {
    openai: '🟢',
    anthropic: '🔴',
    deepseek: '🔵',
    minimax: '🟡',
    dashscope: '🟠',
    siliconflow: '⚪',
    zhipu: '🟣',
    moonshot: '🌙',
    custom: '⚙️'
  }
  return icons[id] || '❓'
}
</script>

<style scoped>
.custom-api-page {
  animation: fadeIn 0.6s ease-in;
}

@keyframes fadeIn {
  from { opacity: 0; }
  to { opacity: 1; }
}

.api-config-container {
  display: grid;
  grid-template-columns: 1fr 400px;
  gap: 20px;
  margin-top: 20px;
}

.config-form {
  min-height: 500px;
}

.form-group {
  margin-bottom: 20px;
}

.form-group label {
  display: block;
  color: var(--ink-light);
  margin-bottom: 8px;
  font-size: 14px;
  letter-spacing: 1px;
}

.hint {
  color: var(--ink-medium);
  font-size: 12px;
  margin-top: 5px;
}

.input-with-toggle {
  position: relative;
  display: flex;
  align-items: center;
}

.input-with-toggle input {
  flex: 1;
  padding-right: 40px;
}

.toggle-btn {
  position: absolute;
  right: 10px;
  background: none;
  border: none;
  cursor: pointer;
  font-size: 16px;
  padding: 5px;
}

.provider-badge {
  display: inline-block;
  padding: 8px 16px;
  border-radius: 20px;
  font-size: 14px;
  font-weight: bold;
  background: var(--bg-tertiary);
  border: 2px solid var(--border-gold);
  color: var(--ink-light);
}

.form-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.help-link {
  color: var(--gold-accent);
  text-decoration: none;
  font-size: 13px;
  padding: 6px 12px;
  border: 1px solid var(--border-gold);
  border-radius: 4px;
  transition: all 0.3s;
}

.help-link:hover {
  background: rgba(212, 168, 67, 0.08);
  border-color: var(--gold-accent);
}

.provider-badge.openai { border-color: #10a37f; color: #10a37f; }
.provider-badge.anthropic { border-color: #d97757; color: #d97757; }
.provider-badge.deepseek { border-color: #4facfe; color: #4facfe; }
.provider-badge.minimax { border-color: #ffd700; color: #ffd700; }
.provider-badge.dashscope { border-color: #ff6b35; color: #ff6b35; }
.provider-badge.siliconflow { border-color: #c0c0c0; color: #c0c0c0; }
.provider-badge.zhipu { border-color: #9333ea; color: #9333ea; }
.provider-badge.moonshot { border-color: #f59e0b; color: #f59e0b; }
.provider-badge.custom { border-color: var(--cinnabar); color: var(--cinnabar); }

.model-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 10px;
}

.model-tag {
  padding: 6px 12px;
  background: rgba(194, 58, 43, 0.15);
  border: 1px solid var(--border-gold);
  border-radius: 12px;
  font-size: 12px;
  color: var(--ink-light);
  cursor: pointer;
  transition: all 0.3s;
}

.model-tag:hover {
  background: var(--cinnabar-dark);
  color: var(--paper-light);
  border-color: var(--cinnabar);
}

.form-actions {
  display: flex;
  gap: 10px;
  margin-top: 30px;
}

.test-result {
  margin-top: 20px;
  padding: 15px;
  border-radius: 6px;
  border-left: 4px solid;
}

.test-result.success {
  background: rgba(45, 80, 22, 0.2);
  border-color: var(--jade-green);
  color: var(--jade-light);
}

.test-result.error {
  background: rgba(194, 58, 43, 0.15);
  border-color: var(--cinnabar);
  color: var(--cinnabar);
}

.providers-list {
  height: fit-content;
}

.loading-small {
  display: flex;
  justify-content: center;
  padding: 20px;
}

.provider-grid {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.provider-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  background: var(--bg-tertiary);
  border: 1px solid var(--border-ink);
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.3s;
}

.provider-item:hover {
  background: var(--bg-secondary);
  border-color: var(--border-gold);
  transform: translateX(5px);
}

.provider-icon {
  font-size: 24px;
}

.provider-info h4 {
  color: var(--paper-white);
  font-size: 14px;
  margin-bottom: 4px;
}

.provider-url {
  color: var(--ink-medium);
  font-size: 11px;
  word-break: break-all;
}

.cinnabar-text {
  color: var(--cinnabar);
  letter-spacing: 1px;
}

@media (max-width: 1200px) {
  .api-config-container {
    grid-template-columns: 1fr;
  }
}
</style>
