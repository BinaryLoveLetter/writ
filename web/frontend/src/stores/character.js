import { defineStore } from "pinia";
import axios from "../utils/axios";
import { charactersFromResponse } from "../utils/charactersPage";

export const useCharacterStore = defineStore("character", {
  state: () => ({
    characters: [],
    loading: false,
  }),

  getters: {
    charactersByNovelId: (state) => (novelId) =>
      state.characters.filter((c) => c.novel_id === novelId),
  },

  actions: {
    async fetchCharacters(novelId) {
      this.loading = true;
      try {
        const params = {};
        if (novelId) params.novel_id = novelId;
        const res = await axios.get("/characters/", { params });
        this.characters = charactersFromResponse(res.data);
        return this.characters;
      } finally {
        this.loading = false;
      }
    },

    async createCharacter(novelId, data) {
      const res = await axios.post("/characters/", {
        ...data,
        novel_id: novelId,
      });
      try {
        await this.fetchCharacters(novelId);
      } catch {
        /* 创建已成功，刷新失败不影响 */
      }
      return res.data;
    },

    async updateCharacter(id, data) {
      const res = await axios.put(`/characters/${id}`, data);
      const idx = this.characters.findIndex((c) => c.id === id);
      if (idx > -1) {
        this.characters[idx] = { ...this.characters[idx], ...data };
      }
      return res.data;
    },

    async deleteCharacter(id, novelId) {
      await axios.delete(`/characters/${id}`);
      this.characters = this.characters.filter((c) => c.id !== id);
      if (novelId) {
        try {
          await this.fetchCharacters(novelId);
        } catch {
          /* 删除已成功，刷新失败不影响 */
        }
      }
    },
  },
});
