<template>
  <AppShell title="仪表盘">
    <div class="card-grid">
      <StatCard label="故事数" :value="stories.length" note="已录入的故事工作单元" />
      <StatCard label="Agent 数量" :value="agents.length" note="当前可切换的智能体" />
      <StatCard label="任务总数" :value="tasks.length" note="包含已完成与排队任务" />
      <StatCard label="运行中任务" :value="runningCount" note="全局串行执行" />
    </div>
    <section class="dashboard-main-grid">
      <div class="panel dashboard-task-panel">
        <div class="panel-header">
          <h2>任务列表</h2>
        </div>
        <div class="dashboard-task-list">
          <article v-for="task in tasks.slice(0, 8)" :key="task.id" class="dashboard-task-item">
            <div>
              <strong>{{ task.target_name || `任务 ${task.id}` }}</strong>
              <div class="muted">{{ task.task_type }} · {{ task.workflow_type || "默认工作流" }}</div>
            </div>
            <span class="tag">{{ statusLabel(task.status) }}</span>
          </article>
        </div>
      </div>

      <div class="panel">
        <div class="panel-header">
          <h2>最近故事</h2>
        </div>
        <div class="recent-story-strip">
          <RouterLink v-for="story in stories.slice(0, 6)" :key="story.id" :to="`/stories/${story.id}`" class="story-card dashboard-story-card">
            <div class="story-card-cover">
              <span v-if="story.cover_image_path" class="story-cover-frame">
                <img :src="story.cover_image_path" :alt="story.name" />
              </span>
              <span v-else class="story-cover-frame story-cover-empty">无封面</span>
            </div>
            <div class="story-card-body">
              <div class="story-card-top">
                <h2>{{ story.name }}</h2>
                <span class="tag">{{ statusLabel(story.status) }}</span>
              </div>
              <p>{{ story.description }}</p>
              <div class="story-meta">
                <span>{{ story.resolution }}</span>
                <span>{{ story.output_path || "未设置输出目录" }}</span>
              </div>
            </div>
          </RouterLink>
        </div>

        <div class="dashboard-recent-assets">
          <div class="panel-header dashboard-sub-header">
            <h2>最近素材</h2>
          </div>
          <div class="recent-asset-strip">
            <RouterLink
              v-for="asset in recentAssets"
              :key="asset.key"
              :to="asset.link"
              class="dashboard-asset-card"
            >
              <span class="dashboard-asset-thumb">
                <img v-if="asset.image_path" :src="asset.image_path" :alt="asset.name" />
                <span v-else>无图</span>
              </span>
              <div class="dashboard-asset-info">
                <div class="dashboard-asset-top">
                  <strong>{{ asset.name }}</strong>
                  <span class="tag">{{ asset.typeLabel }}</span>
                </div>
                <p>{{ asset.summary || "暂无描述" }}</p>
                <div class="story-meta">
                  <span>{{ asset.story_name || "公共素材" }}</span>
                  <span>{{ formatDate(asset.created_at) }}</span>
                </div>
              </div>
            </RouterLink>
            <div v-if="!recentAssets.length" class="empty-panel muted">暂无素材</div>
          </div>
        </div>
      </div>
    </section>
  </AppShell>
</template>

<script setup>
import { computed, onMounted, ref } from "vue";

import { api } from "../api/client";
import AppShell from "../components/AppShell.vue";
import StatCard from "../components/StatCard.vue";
import { useAppStore } from "../stores/app";
import { useStoryStore } from "../stores/story";
import { statusLabel } from "../utils/status";

const appStore = useAppStore();
const storyStore = useStoryStore();
const assetLibrary = ref({
  characters: [],
  scenes: [],
  props: [],
});

const stories = computed(() => storyStore.stories);
const agents = computed(() => appStore.agents);
const tasks = computed(() => appStore.tasks);
const runningCount = computed(() => appStore.tasks.filter((item) => item.status === "running").length);
const recentAssets = computed(() => {
  const typedAssets = [
    ...assetLibrary.value.characters.map((item) => normalizeAsset(item, "character")),
    ...assetLibrary.value.scenes.map((item) => normalizeAsset(item, "scene")),
    ...assetLibrary.value.props.map((item) => normalizeAsset(item, "prop")),
  ];
  return typedAssets
    .sort((left, right) => new Date(right.created_at || 0) - new Date(left.created_at || 0))
    .slice(0, 3);
});

onMounted(async () => {
  await Promise.all([appStore.bootstrap(), storyStore.fetchStories(), fetchAssets()]);
});

async function fetchAssets() {
  assetLibrary.value = await api.get("/api/assets");
}

function normalizeAsset(item, type) {
  const typeLabelMap = {
    character: "角色",
    scene: "场景",
    prop: "道具",
  };
  const tab = type === "character" ? "characters" : "assets";
  const summary = type === "character" ? item.personality || item.appearance : item.description;
  return {
    ...item,
    type,
    typeLabel: typeLabelMap[type],
    key: `${type}-${item.id}`,
    summary,
    link: `/stories/${item.story_id}?tab=${tab}&assetType=${type}&assetId=${item.id}`,
  };
}

function formatDate(value) {
  if (!value) return "-";
  return new Date(value).toLocaleDateString("zh-CN");
}
</script>
