import { defineStore } from 'pinia'
import { ref } from 'vue'
import axios from '../utils/axios'

export const useApiConfigStore = defineStore('apiConfig', () => {
  const configs = ref([])
  const providers = ref([])
  const loading = ref(false)

  async function fetchProviders() {
    loading.value = true
    try {
      const res = await axios.get('/custom-api/providers')
      providers.value = res.data.data || res.data || []
    } finally {
      loading.value = false
    }
  }

  async function testConnection(data) {
    const res = await axios.post('/custom-api/test-connection', data)
    return res.data
  }

  async function saveConfig(data) {
    const res = await axios.post('/custom-api/save-config', data)
    return res.data
  }

  async function fetchConfigs() {
    loading.value = true
    try {
      const res = await axios.get('/config/')
      configs.value = res.data.data || res.data || []
    } finally {
      loading.value = false
    }
  }

  async function deleteConfig(id) {
    await axios.delete(`/config/${id}`)
    configs.value = configs.value.filter(c => c.id !== id)
  }

  return { configs, providers, loading, fetchProviders, testConnection, saveConfig, fetchConfigs, deleteConfig }
})
