import { createRouter, createWebHistory } from "vue-router";

import AgentView from "../views/AgentView.vue";
import AssetLibraryView from "../views/AssetLibraryView.vue";
import DashboardView from "../views/DashboardView.vue";
import StoryDetailView from "../views/StoryDetailView.vue";
import StoryListView from "../views/StoryListView.vue";
import StoryboardDetailView from "../views/StoryboardDetailView.vue";
import SystemSettingsView from "../views/SystemSettingsView.vue";
import TaskQueueView from "../views/TaskQueueView.vue";

const routes = [
  { path: "/", redirect: "/dashboard" },
  { path: "/dashboard", component: DashboardView },
  { path: "/stories", component: StoryListView },
  { path: "/stories/:id", component: StoryDetailView, props: true },
  { path: "/assets", component: AssetLibraryView },
  { path: "/storyboards/:id", component: StoryboardDetailView, props: true },
  { path: "/agents", component: AgentView },
  { path: "/tasks", component: TaskQueueView },
  { path: "/settings", component: SystemSettingsView },
];

export default createRouter({
  history: createWebHistory(),
  routes,
});
