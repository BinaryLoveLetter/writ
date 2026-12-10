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
      const requestData = { ...data };
      const res = await axios.put(`/chapters/detail/${chapterId}`, requestData);
      const result = res.data?.data || res.data || {};
      const savedFields = { ...requestData };
      delete savedFields.expected_content_version;
      if (result.content_version) {
        savedFields.content_version = result.content_version;
      }
      const canUpdateCachedChapter = (chapter) =>
        chapter?.id === chapterId &&
        (!requestData.expected_content_version ||
          chapter.content_version === requestData.expected_content_version);
      if (canUpdateCachedChapter(this.currentChapter)) {
        this.currentChapter = { ...this.currentChapter, ...savedFields };
      }
      this.chapters = this.chapters.map((chapter) =>
        canUpdateCachedChapter(chapter)
          ? { ...chapter, ...savedFields }
          : chapter,
      );
      return result;
    },

    async deleteChapter(chapterId) {
      await axios.delete(`/chapters/${chapterId}`);
      this.chapters = this.chapters.filter((c) => c.id !== chapterId);
      if (this.currentChapter?.id === chapterId) this.currentChapter = null;
    },
  },
});
