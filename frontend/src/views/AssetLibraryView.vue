<template>
  <AppShell title="素材库">
    <template #actions>
      <div class="inline-actions">
        <button class="secondary-button" @click="openCreate('character')">新增角色</button>
        <button class="secondary-button" @click="openCreate('scene')">新增场景</button>
        <button class="secondary-button" @click="openCreate('prop')">新增道具</button>
      </div>
    </template>

    <section class="panel asset-library-panel">
      <div class="panel-header">
        <div class="tab-bar">
          <button
            v-for="tab in tabs"
            :key="tab.value"
            class="tab-button"
            :class="{ active: activeType === tab.value }"
            @click="activeType = tab.value"
          >
            {{ tab.label }}
          </button>
        </div>
      </div>

      <div class="table-scroll">
        <table class="data-table">
          <thead>
            <tr>
              <th>缩略图</th>
              <th>名称</th>
              <th>所属故事</th>
              <th>{{ activeType === "character" ? "年龄/性格" : "描述" }}</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in currentItems" :key="`${activeType}-${item.id}`">
              <td>
                <img v-if="item.image_path" class="asset-thumb-small" :src="item.image_path" alt="" />
                <span v-else class="thumb-empty">无图</span>
              </td>
              <td>{{ item.name }}</td>
              <td>{{ item.story_name || "-" }}</td>
              <td>{{ activeType === "character" ? characterSummary(item) : item.description || "-" }}</td>
              <td>
                <RouterLink class="secondary-button" :to="detailLink(item)">详情</RouterLink>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <div v-if="createDialog.visible" class="modal-overlay">
      <form class="modal-panel" @submit.prevent="submitCreate">
        <div class="modal-header">
          <h2>{{ createTitle }}</h2>
          <button type="button" class="ghost-button" @click="createDialog.visible = false">关闭</button>
        </div>

        <label class="form-field">
          <span>所属故事</span>
          <select v-model.number="assetForm.story_id">
            <option :value="0">公共类别</option>
            <option v-for="item in stories" :key="item.id" :value="item.id">{{ item.name }}</option>
          </select>
        </label>
        <label class="form-field">
          <span>名称</span>
          <input v-model.trim="assetForm.name" required />
        </label>
        <template v-if="createDialog.type === 'character'">
          <label class="form-field">
            <span>性别</span>
            <input v-model.trim="assetForm.gender" />
          </label>
          <label class="form-field">
            <span>年龄</span>
            <input v-model.trim="assetForm.age" placeholder="例如 28 / 青年 / 未知" />
          </label>
          <label class="form-field">
            <span>性格</span>
            <textarea v-model.trim="assetForm.personality" />
          </label>
          <label class="form-field">
            <span>备注</span>
            <textarea v-model.trim="assetForm.appearance" />
          </label>
        </template>
        <template v-else>
          <label class="form-field">
            <span>描述</span>
            <textarea v-model.trim="assetForm.description" />
          </label>
        </template>

        <div class="inline-actions modal-actions">
          <button type="button" class="secondary-button" @click="createDialog.visible = false">取消</button>
          <button class="primary-button">保存</button>
        </div>
      </form>
    </div>
  </AppShell>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from "vue";

import { api } from "../api/client";
import AppShell from "../components/AppShell.vue";

const tabs = [
  { label: "角色", value: "character" },
  { label: "场景", value: "scene" },
  { label: "道具", value: "prop" },
];

const activeType = ref("character");
const stories = ref([]);
const assets = reactive({
  characters: [],
  scenes: [],
  props: [],
});
const createDialog = reactive({
  visible: false,
  type: "character",
});
const assetForm = reactive({
  story_id: 0,
  name: "",
  gender: "",
  age: "",
  personality: "",
  appearance: "",
  description: "",
});

const currentItems = computed(() => {
  if (activeType.value === "character") return assets.characters;
  if (activeType.value === "scene") return assets.scenes;
  return assets.props;
});

const createTitle = computed(() => {
  if (createDialog.type === "character") return "新增角色";
  if (createDialog.type === "scene") return "新增场景";
  return "新增道具";
});

onMounted(async () => {
  await Promise.all([fetchAssets(), fetchStories()]);
});

async function fetchAssets() {
  const data = await api.get("/api/assets");
  assets.characters = data.characters;
  assets.scenes = data.scenes;
  assets.props = data.props;
}

async function fetchStories() {
  stories.value = await api.get("/api/stories");
}

function openCreate(type) {
  createDialog.type = type;
  createDialog.visible = true;
  assetForm.story_id = 0;
  assetForm.name = "";
  assetForm.gender = "";
  assetForm.age = "";
  assetForm.personality = "";
  assetForm.appearance = "";
  assetForm.description = "";
}

async function submitCreate() {
  if (createDialog.type === "character") {
    await api.post("/api/assets/characters", {
      story_id: assetForm.story_id || null,
      name: assetForm.name,
      gender: assetForm.gender,
      age: assetForm.age,
      personality: assetForm.personality,
      appearance: assetForm.appearance,
      clothing: "",
      style_keywords: "",
      storyboard_refs: "",
    });
  } else if (createDialog.type === "scene") {
    await api.post("/api/assets/scenes", {
      story_id: assetForm.story_id || null,
      name: assetForm.name,
      description: assetForm.description,
      style_keywords: "",
    });
  } else {
    await api.post("/api/assets/props", {
      story_id: assetForm.story_id || null,
      name: assetForm.name,
      description: assetForm.description,
      style_keywords: "",
    });
  }
  createDialog.visible = false;
  activeType.value = createDialog.type;
  await fetchAssets();
}

function detailLink(item) {
  const tab = activeType.value === "character" ? "characters" : "assets";
  return `/stories/${item.story_id}?tab=${tab}&assetType=${activeType.value}&assetId=${item.id}`;
}

function characterSummary(item) {
  return [item.age, item.personality || item.appearance].filter(Boolean).join(" / ") || "-";
}
</script>

<style scoped>
.asset-library-panel {
  min-height: 0;
  flex: 1;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.asset-thumb-small {
  width: 104px;
  height: 68px;
  object-fit: cover;
  border-radius: 20px;
  display: block;
}
</style>
