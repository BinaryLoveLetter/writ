import { defineStore } from "pinia";
import axios from "../utils/axios";
import {
  chapterFromResponse,
  chaptersFromResponse,
} from "../utils/chapterStoreData";

export const useChapterStore = defineStore("chapter", {
  state: () => ({
    chapters: [],
    currentChapter: null,
    loading: false,
  }),

  getters: {
    chaptersByNovelId: (state) => (novelId) =>
      state.chapters.filter((c) => c.novel_id === novelId),
    currentChapterId: (state) => state.currentChapter?.id || null,
  },

  actions: {
    async fetchChapters(novelId) {
      this.loading = true;
      try {
        const res = await axios.get("/chapters/", {
          params: { novel_id: novelId },
        });
        this.chapters = chaptersFromResponse(res.data);
        return this.chapters;
      } finally {
        this.loading = false;
      }
    },

    async fetchChapterDetail(chapterId) {
      this.loading = true;
      try {
        const res = await axios.get(`/chapters/detail/${chapterId}`);
        this.currentChapter = chapterFromResponse(res.data);
        return this.currentChapter;
      } catch (error) {
        this.currentChapter = null;
        throw error;
      } finally {
        this.loading = false;
      }
    },

    async createChapter(data) {
      const res = await axios.post("/chapters/", data);
      return res.data;
    },

    async updateChapter(chapterId, data) {
      await axios.put(`/chapters/detail/${chapterId}`, data);
      if (this.currentChapter?.id === chapterId) {
        this.currentChapter = { ...this.currentChapter, ...data };
      }
    },

    async deleteChapter(chapterId) {
      await axios.delete(`/chapters/${chapterId}`);
      this.chapters = this.chapters.filter((c) => c.id !== chapterId);
      if (this.currentChapter?.id === chapterId) this.currentChapter = null;
    },
  },
});
