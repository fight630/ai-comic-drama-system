<template>
  <AppShell title="故事管理">
    <template #actions>
      <button class="primary-button" @click="openCreateDialog">新建故事</button>
    </template>

    <section class="panel story-list-panel">
      <div class="list-stack story-list-scroll">
        <RouterLink v-for="story in storyStore.stories" :key="story.id" :to="`/stories/${story.id}`" class="story-card story-card-with-cover">
          <div class="story-card-cover">
            <button
              v-if="story.cover_image_path"
              class="story-cover-frame"
              @click.stop.prevent="openImagePreview(storyImages, storyImages.findIndex((item) => item.id === story.id))"
            >
              <img :src="story.cover_image_path" :alt="story.name" />
            </button>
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
    </section>

    <ImageLightbox
      :visible="imagePreview.visible"
      :images="imagePreview.images"
      :initial-index="imagePreview.initialIndex"
      @close="closeImagePreview"
    />

    <div v-if="createDialog.visible" class="modal-overlay" @click.self="closeCreateDialog">
      <section class="modal-panel create-story-dialog">
        <header class="modal-header">
          <div>
            <div class="eyebrow">Create Story</div>
            <h2>新建故事</h2>
          </div>
          <button class="ghost-button" @click="closeCreateDialog">关闭</button>
        </header>

        <label class="form-field">
          <span>故事名称</span>
          <input v-model.trim="createDialog.form.name" placeholder="请输入故事名称" />
        </label>
        <label class="form-field">
          <span>故事简介</span>
          <textarea v-model.trim="createDialog.form.description" rows="5" placeholder="请输入故事简介" />
        </label>
        <label class="form-field">
          <span>备注</span>
          <textarea v-model.trim="createDialog.form.notes" rows="3" placeholder="请输入备注" />
        </label>

        <div class="inline-actions modal-actions">
          <button class="secondary-button" @click="closeCreateDialog">取消</button>
          <button class="primary-button" :disabled="creatingStory || !createDialog.form.name" @click="createStory">
            {{ creatingStory ? "保存中..." : "保存" }}
          </button>
        </div>
      </section>
    </div>
  </AppShell>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from "vue";

import { api } from "../api/client";
import AppShell from "../components/AppShell.vue";
import ImageLightbox from "../components/ImageLightbox.vue";
import { useAppStore } from "../stores/app";
import { useStoryStore } from "../stores/story";
import { statusLabel } from "../utils/status";

const appStore = useAppStore();
const storyStore = useStoryStore();
const creatingStory = ref(false);
const imagePreview = reactive({
  visible: false,
  images: [],
  initialIndex: 0,
});
const createDialog = reactive({
  visible: false,
  form: {
    name: "",
    description: "",
    notes: "",
  },
});
const storyImages = computed(() =>
  storyStore.stories
    .filter((item) => item.cover_image_path)
    .map((item) => ({ id: item.id, src: item.cover_image_path, title: item.name })),
);

onMounted(() => {
  storyStore.fetchStories();
  appStore.fetchAgents();
});

function openCreateDialog() {
  createDialog.visible = true;
  createDialog.form.name = "";
  createDialog.form.description = "";
  createDialog.form.notes = "";
}

function closeCreateDialog() {
  if (creatingStory.value) return;
  createDialog.visible = false;
}

async function createStory() {
  if (!createDialog.form.name) return;
  creatingStory.value = true;
  try {
    await api.post("/api/stories", {
      name: createDialog.form.name,
      description: createDialog.form.description,
      resolution: "1080x1920",
      notes: createDialog.form.notes,
      output_path: "F:\\videos\\new_story",
      style_tags: "剧情",
      agent_id: appStore.agents[0]?.id ?? null,
    });
    await storyStore.fetchStories();
    createDialog.visible = false;
  } finally {
    creatingStory.value = false;
  }
}

function openImagePreview(images, initialIndex = 0) {
  imagePreview.visible = true;
  imagePreview.images = images;
  imagePreview.initialIndex = Math.max(initialIndex, 0);
}

function closeImagePreview() {
  imagePreview.visible = false;
  imagePreview.images = [];
  imagePreview.initialIndex = 0;
}
</script>
