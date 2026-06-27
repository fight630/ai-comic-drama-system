/**
 * 全局基础状态：agents / tasks / settings / 初始化
 */
import { defineStore } from "pinia";
import { api } from "../api/client";

export const useAppStore = defineStore("app", {
  state: () => ({
    agents: [],
    tasks: [],
    settings: [],
    loading: false,
  }),

  actions: {
    async bootstrap() {
      await Promise.all([
        this.fetchAgents(),
        this.fetchTasks(),
        this.fetchSettings(),
      ]);
    },

    async fetchAgents() {
      this.agents = await api.get("/api/agents");
    },

    async fetchTasks() {
      this.tasks = await api.get("/api/tasks");
    },

    async fetchSettings() {
      this.settings = await api.get("/api/settings");
    },
  },
});
