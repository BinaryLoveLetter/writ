import { defineStore } from 'pinia'
import { ref } from 'vue'
import axios from '../utils/axios'

export const useReferenceStore = defineStore('reference', () => {
  const references = ref([])
  const loading = ref(false)

  async function fetchReferences() {
    loading.value = true
    try {
      const res = await axios.get('/references/')
      references.value = res.data.data || res.data || []
    } finally {
      loading.value = false
    }
  }

  async function addReference(data) {
    const res = await axios.post('/references/add-reference', data)
    await fetchReferences()
    return res.data
  }

  async function deleteReference(id, novelId) {
    await axios.delete(`/references/${id}`)
    references.value = references.value.filter(r => r.id !== id)
  }

  return { references, loading, fetchReferences, addReference, deleteReference }
})
