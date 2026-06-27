/**
 * 故事状态：列表 / 详情 / 分镜详情
 */
import { defineStore } from "pinia";
import { api } from "../api/client";

export const useStoryStore = defineStore("story", {
  state: () => ({
    stories: [],
    storyDetail: null,
    storyboardDetail: null,
  }),

  actions: {
    async fetchStories() {
      this.stories = await api.get("/api/stories");
    },

    async fetchStoryDetail(id, options = {}) {
      this.storyDetail = await api.get(`/api/stories/${id}`);
      return this.storyDetail;
    },

    async fetchStoryboardDetail(id) {
      this.storyboardDetail = await api.get(`/api/storyboards/${id}`);
      return this.storyboardDetail;
    },
  },
});
