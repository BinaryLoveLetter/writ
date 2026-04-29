import { defineStore } from 'pinia'
import axios from '../utils/axios'

export const useNovelStore = defineStore('novel', {
  state: () => ({
    novels: [],
    currentNovel: null,
    loading: false
  }),

  getters: {
    novelById: (state) => (id) => state.novels.find(n => n.id === id),
    totalWords: (state) => state.novels.reduce((sum, n) => sum + (n.word_count || 0), 0)
  },

  actions: {
    async fetchNovels(force = false) {
      if (!force && this.novels.length > 0) return this.novels
      this.loading = true
      try {
        const res = await axios.get('/novels/')
        this.novels = res.data.data || res.data || []
        return this.novels
      } finally {
        this.loading = false
      }
    },

    async fetchNovelById(id) {
      this.loading = true
      try {
        const res = await axios.get(`/novels/${id}`)
        this.currentNovel = res.data.data || res.data
        return this.currentNovel
      } finally {
        this.loading = false
      }
    },

    async createNovel(data) {
      const res = await axios.post('/novels/', data)
      await this.fetchNovels(true)
      return res.data
    },

    async updateNovel(id, data) {
      await axios.put(`/novels/${id}`, data)
      await this.fetchNovels(true)
    },

    async deleteNovel(id) {
      await axios.delete(`/novels/${id}`)
      this.novels = this.novels.filter(n => n.id !== id)
      if (this.currentNovel?.id === id) this.currentNovel = null
    }
  }
})
