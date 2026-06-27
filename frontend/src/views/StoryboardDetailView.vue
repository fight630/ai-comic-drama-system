<template>
  <AppShell :title="board ? `分镜 ${board.sequence_number}` : '分镜详情'">
    <template #title-prefix>
      <button
        v-if="board"
        class="storyboard-back-button"
        type="button"
        aria-label="返回分镜列表"
        title="返回分镜列表"
        @click="backToStoryboardList"
      >
        &lt;
      </button>
    </template>

    <template #actions>
      <div class="inline-actions">
        <button class="secondary-button" @click="generateScene">生成分镜图</button>
        <button class="primary-button" @click="generateVideo(board?.sub_storyboards?.[0]?.id)">基于分镜图生成视频</button>
      </div>
    </template>

    <template v-if="board">
      <section class="storyboard-detail-layout" :class="{ collapsed: chatCollapsed }">
        <div class="storyboard-detail-main">
          <section class="storyboard-three-column">
            <aside class="storyboard-config-column">
              <article class="panel storyboard-config-card">
                <h2>分镜基本信息</h2>
                <div class="storyboard-status-row">
                  <span class="tag">分镜状态：{{ statusLabel(board.status) }}</span>
                  <span class="tag">视频状态：{{ statusLabel(board.video_status) }}</span>
                </div>
                <div class="storyboard-field-grid">
                  <label class="form-field">
                    <span>序号</span>
                    <input :value="String(board.sequence_number).padStart(2, '0')" disabled />
                  </label>
                  <label class="form-field">
                    <span>场景名称</span>
                    <input v-model="form.title" maxlength="20" />
                  </label>
                </div>
              </article>

              <article class="panel storyboard-config-card">
                <div class="panel-header">
                  <h2>脚本关联</h2>
                  <button class="ghost-button" @click="sendToChat">加入问答</button>
                </div>
                <div class="script-link-card">
                  <div class="script-quote">“</div>
                  <textarea v-model="form.description" rows="4" />
                  <div class="script-link-footer">
                    <span>脚本：{{ storyStore.storyDetail?.name || "-" }} · 分镜 {{ board.sequence_number }}</span>
                  </div>
                </div>
              </article>

              <article class="panel storyboard-config-card">
                <h2>视觉配置</h2>
                <label class="form-field">
                  <span>风格选择</span>
                  <select v-model="visualStyle">
                    <option value="写实">写实</option>
                    <option value="漫画">漫画</option>
                    <option value="电影感">电影感</option>
                    <option value="国风">国风</option>
                  </select>
                </label>
                <div class="form-field">
                  <span>画面比例</span>
                  <div class="segmented-control">
                    <button
                      v-for="ratio in aspectRatios"
                      :key="ratio"
                      type="button"
                      :class="{ active: selectedAspectRatio === ratio }"
                      @click="applyAspectRatio(ratio)"
                    >
                      {{ ratio }}
                    </button>
                  </div>
                </div>
                <div class="form-field">
                  <span>镜头类型</span>
                  <div class="segmented-control segmented-control-wrap">
                    <button
                      v-for="camera in cameraTypes"
                      :key="camera"
                      type="button"
                      :class="{ active: form.camera_type === camera }"
                      @click="form.camera_type = camera"
                    >
                      {{ camera }}
                    </button>
                  </div>
                </div>
                <div class="form-field">
                  <span>氛围标签</span>
                  <div class="tag-input-box">
                    <span v-for="tag in atmosphereTagList" :key="tag" class="asset-token">
                      {{ tag }}
                      <button type="button" class="token-remove" @click="removeAtmosphereTag(tag)">×</button>
                    </span>
                    <input
                      v-model="atmosphereDraft"
                      class="tag-input"
                      placeholder="输入后回车"
                      @keydown.enter.prevent="addAtmosphereTag(atmosphereDraft)"
                    />
                  </div>
                  <div class="segmented-control segmented-control-tags">
                    <button
                      v-for="tag in systemAtmosphereTags"
                      :key="tag"
                      type="button"
                      :class="{ active: atmosphereTagList.includes(tag) }"
                      @click="toggleAtmosphereTag(tag)"
                    >
                      {{ tag }}
                    </button>
                  </div>
                </div>
              </article>

              <article class="panel storyboard-config-card">
                <h2>素材关联</h2>
                <label class="form-field">
                  <span>角色选择</span>
                  <select v-model="selectedCharacterToAdd" @change="addSelectedCharacter">
                    <option value="">选择角色</option>
                    <option
                      v-for="item in availableCharacters"
                      :key="item.id"
                      :value="item.id"
                    >
                      {{ item.name }}
                    </option>
                  </select>
                </label>
                <div class="asset-token-row">
                  <span v-for="item in selectedCharacters" :key="item.id" class="asset-token">
                    {{ item.name }}
                    <button type="button" class="token-remove" @click="removeSelectedCharacter(item.id)">×</button>
                  </span>
                  <span v-if="!selectedCharacters.length" class="muted">暂无角色</span>
                </div>
                <label class="form-field">
                  <span>场景/道具选择</span>
                  <select v-model="selectedAssetToAdd" @change="addSelectedAsset">
                    <option value="">选择场景或道具</option>
                    <option
                      v-for="item in availableAssets"
                      :key="item.key"
                      :value="item.key"
                    >
                      {{ item.name }}
                    </option>
                  </select>
                </label>
                <div class="asset-token-row">
                  <span v-for="item in selectedAssets" :key="item.key" class="asset-token">
                    {{ item.name }}
                    <button type="button" class="token-remove" @click="removeSelectedAsset(item.key)">×</button>
                  </span>
                  <span v-if="!selectedAssets.length" class="muted">暂无素材</span>
                </div>
              </article>

              <article class="panel storyboard-config-card">
                <h2>生成设置</h2>
                <div class="storyboard-field-grid">
                  <label class="form-field">
                    <span>视频时长</span>
                    <input v-model.number="form.duration" type="number" min="1" step="0.5" />
                  </label>
                  <label class="form-field">
                    <span>帧率</span>
                    <input v-model.number="form.frame_rate" type="number" min="1" />
                  </label>
                  <label class="form-field">
                    <span>宽度</span>
                    <input v-model.number="resolutionForm.width" type="number" min="1" @input="updateHeightFromRatio" />
                  </label>
                  <label class="form-field">
                    <span>高度</span>
                    <input v-model.number="resolutionForm.height" type="number" min="1" @input="updateWidthFromRatio" />
                  </label>
                  <label class="form-field">
                    <span>比例</span>
                    <select v-model="resolutionForm.ratio">
                      <option v-for="ratio in resolutionRatios" :key="ratio.value" :value="ratio.value">
                        {{ ratio.label }}
                      </option>
                    </select>
                  </label>
                  <label class="inherit-toggle resolution-lock-toggle">
                    <input v-model="resolutionForm.lockRatio" type="checkbox" />
                    <span>锁定宽高</span>
                  </label>
                </div>
                <button class="primary-button storyboard-generate-button" @click="generateVideo(board?.sub_storyboards?.[0]?.id)">
                  生成视频
                </button>
                <button class="secondary-button" @click="saveBoard">保存配置</button>
              </article>
            </aside>

            <article class="panel storyboard-workbench">
              <div class="workbench-section">
                <div class="panel-header">
                  <h2>分镜图预览</h2>
                  <div class="inline-actions">
                    <span class="tag">{{ statusLabel(board.video_status) }}</span>
                    <button class="secondary-button" @click="generateScene">生成分镜图</button>
                  </div>
                </div>
                <div class="storyboard-thumb-strip">
                  <article v-for="item in storyboardImages" :key="item.id" class="storyboard-thumb-card">
                    <button
                      v-if="item.image"
                      class="thumb-slot storyboard-thumb"
                      @click="openImagePreview(storyboardPreviewImages, storyboardPreviewImages.findIndex((image) => image.id === item.id))"
                    >
                      <img :src="item.image" :alt="item.title" />
                    </button>
                    <span v-else class="thumb-empty storyboard-thumb">无图</span>
                    <button v-if="item.deleteable" class="thumb-remove" title="删除" @click="removeStoryboardImage(item)">
                      ×
                    </button>
                    <div class="storyboard-thumb-title">{{ item.title }}</div>
                  </article>
                </div>
              </div>

              <div class="workbench-section workbench-videos">
                <div class="panel-header">
                  <h2>分镜视频列表</h2>
                </div>
                <div class="sub-storyboard-list">
                  <article v-for="sub in board.sub_storyboards" :key="sub.id" class="sub-storyboard-card">
                    <div class="sub-storyboard-head">
                      <div>
                        <strong>{{ board.sequence_number }}-{{ sub.sequence_number }}</strong>
                        <div class="muted">{{ sub.description }}</div>
                      </div>
                      <div class="inline-actions">
                        <label class="inherit-toggle">
                          <input v-model="sub.inherit_last_frame" type="checkbox" />
                          <span>继承上一尾帧</span>
                        </label>
                        <button class="secondary-button" @click="generateVideo(sub.id, sub.inherit_last_frame)">生成视频</button>
                      </div>
                    </div>

                    <div class="video-version-strip">
                      <article v-for="version in sub.video_versions" :key="version.id" class="video-version-card">
                        <button class="video-version-cover" @click="openImagePreview(videoVersionImages, videoVersionImages.findIndex((image) => image.id === version.id))">
                          <img :src="version.cover_image_path" :alt="version.file_path" />
                        </button>
                        <div class="video-version-meta">
                          <strong>{{ version.file_path }}</strong>
                          <div class="muted">版本 {{ version.version_number }} · {{ statusLabel(version.status) }}</div>
                          <div class="muted">{{ formatTime(version.created_at) }}</div>
                        </div>
                        <div class="inline-actions">
                          <button class="secondary-button" @click="setCurrentVersion(version.id)">设为当前</button>
                          <button class="secondary-button" @click="openImagePreview(videoVersionImages, videoVersionImages.findIndex((image) => image.id === version.id))">预览</button>
                        </div>
                      </article>
                    </div>
                  </article>
                </div>
              </div>
            </article>
          </section>
        </div>

        <ChatPanel
          :sessions="storyStore.storyDetail?.chat_sessions || []"
          :messages="chatStore.chatMessages"
          :agents="appStore.agents"
          :active-session-id="chatStore.activeSessionId"
          :collapsed="chatCollapsed"
          :width="chatWidth"
          @send="sendMessage"
          @new-session="createSession"
          @switch-session="switchSession"
          @toggle-collapse="chatCollapsed = !chatCollapsed"
          @start-resize="startResize"
        />
      </section>

      <ImageLightbox
        :visible="imagePreview.visible"
        :images="imagePreview.images"
        :initial-index="imagePreview.initialIndex"
        @close="closeImagePreview"
      />
    </template>
  </AppShell>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";

import { api } from "../api/client";
import AppShell from "../components/AppShell.vue";
import ChatPanel from "../components/ChatPanel.vue";
import ImageLightbox from "../components/ImageLightbox.vue";
import { useAppStore } from "../stores/app";
import { useStoryStore } from "../stores/story";
import { useChatStore } from "../stores/chat";
import { statusLabel } from "../utils/status";

const route = useRoute();
const router = useRouter();
const appStore = useAppStore();
const storyStore = useStoryStore();
const chatStore = useChatStore();
const chatCollapsed = ref(false);
const chatWidth = ref(380);
const aspectRatios = ["16:9", "9:16", "1:1"];
const cameraTypes = ["远景", "中景", "近景", "特写"];
const systemAtmosphereTags = ["浪漫", "温馨", "悬疑", "紧张", "压迫", "治愈", "孤独", "热血", "梦幻", "暗黑"];
const visualStyle = ref("写实");
const atmosphereDraft = ref("");
const selectedCharacterToAdd = ref("");
const selectedAssetToAdd = ref("");
const resolutionRatios = [
  { label: "4:3", value: "4:3" },
  { label: "3:4", value: "3:4" },
  { label: "16:9", value: "16:9" },
  { label: "9:16", value: "9:16" },
  { label: "1:1", value: "1:1" },
];

const form = reactive({
  title: "",
  description: "",
  duration: 5,
  camera_type: "",
  atmosphere_tags: "",
  frame_rate: 24,
  size: "",
});
const resolutionForm = reactive({
  width: 1080,
  height: 1920,
  ratio: "9:16",
  lockRatio: true,
});
const selectedMaterialIds = reactive({
  characterIds: [],
  sceneIds: [],
  propIds: [],
});
const imagePreview = reactive({
  visible: false,
  images: [],
  initialIndex: 0,
});

const board = computed(() => storyStore.storyboardDetail);
const storyboardImages = computed(() =>
  (board.value?.sub_storyboards || []).map((item) => {
    const current = item.video_versions.find((version) => version.is_current) || item.video_versions[0];
    return {
      id: item.id,
      title: `${board.value.sequence_number}-${item.sequence_number}`,
      image: current?.cover_image_path || "",
      deleteable: true,
    };
  }),
);
const storyboardPreviewImages = computed(() =>
  storyboardImages.value
    .filter((item) => item.image)
    .map((item) => ({ id: item.id, src: item.image, title: item.title })),
);
const videoVersionImages = computed(() =>
  (board.value?.sub_storyboards || []).flatMap((sub) =>
    sub.video_versions
      .filter((version) => version.cover_image_path)
      .map((version) => ({ id: version.id, src: version.cover_image_path, title: version.file_path })),
  ),
);
const selectedAspectRatio = computed(() => {
  const [width, height] = String(form.size || "").split(/[xX*]/).map(Number);
  if (!width || !height) return "9:16";
  const ratio = width / height;
  if (Math.abs(ratio - 16 / 9) < 0.02) return "16:9";
  if (Math.abs(ratio - 1) < 0.02) return "1:1";
  return "9:16";
});
const atmosphereTagList = computed(() => splitTags(form.atmosphere_tags));
const availableCharacters = computed(() => storyStore.storyDetail?.characters || []);
const availableAssets = computed(() => [
  ...(storyStore.storyDetail?.scenes || []).map((item) => ({ ...item, type: "scene", key: `scene-${item.id}` })),
  ...(storyStore.storyDetail?.props || []).map((item) => ({ ...item, type: "prop", key: `prop-${item.id}` })),
]);
const selectedCharacters = computed(() =>
  availableCharacters.value.filter((item) => selectedMaterialIds.characterIds.includes(item.id)),
);
const selectedAssets = computed(() =>
  availableAssets.value.filter(
    (item) =>
      (item.type === "scene" && selectedMaterialIds.sceneIds.includes(item.id)) ||
      (item.type === "prop" && selectedMaterialIds.propIds.includes(item.id)),
  ),
);

onMounted(refresh);

onBeforeUnmount(() => {
  window.removeEventListener("mousemove", handleResize);
  window.removeEventListener("mouseup", stopResize);
});

watch(
  () => resolutionForm.ratio,
  () => {
    updateHeightFromRatio();
  },
);

async function refresh() {
  await appStore.fetchAgents();
  await storyStore.fetchStoryboardDetail(route.params.id);
  if (!storyStore.storyDetail || storyStore.storyDetail.id !== storyStore.storyboardDetail?.story_id) {
    await storyStore.fetchStoryDetail(storyStore.storyboardDetail.story_id);
  }

  // 初始化聊天会话
  const storyId = storyStore.storyboardDetail?.story_id;
  if (storyId) {
    const sessions = storyStore.storyDetail?.chat_sessions || [];
    const keepActiveId = chatStore.activeSessionId;
    const defaultSession =
      sessions.find((s) => s.id === keepActiveId) ||
      sessions.find((s) => s.is_default) ||
      sessions[0];
    if (defaultSession?.id) {
      chatStore.setActiveSession(defaultSession.id);
      await chatStore.fetchMessages(storyId, defaultSession.id);
    }
  }
  Object.assign(form, {
    ...storyStore.storyboardDetail,
    frame_rate: storyStore.storyboardDetail?.frame_rate || storyStore.storyDetail?.frame_rate || 24,
    size: storyStore.storyboardDetail?.size || storyStore.storyDetail?.resolution || "",
  });
  selectedMaterialIds.characterIds = (storyStore.storyboardDetail?.characters || []).map((item) => item.id);
  selectedMaterialIds.sceneIds = (storyStore.storyboardDetail?.scenes || []).map((item) => item.id);
  selectedMaterialIds.propIds = (storyStore.storyboardDetail?.props || []).map((item) => item.id);
  syncResolutionForm(form.size || storyStore.storyDetail?.resolution);
}

async function saveBoard() {
  form.size = `${resolutionForm.width || 1080}x${resolutionForm.height || 1920}`;
  await api.put(`/api/storyboards/${route.params.id}`, {
    ...form,
    character_ids: selectedMaterialIds.characterIds,
    scene_ids: selectedMaterialIds.sceneIds,
    prop_ids: selectedMaterialIds.propIds,
  });
  await refresh();
}

function splitTags(value) {
  return String(value || "")
    .split(/[,，\n]/)
    .map((item) => item.trim())
    .filter(Boolean);
}

function syncAtmosphereTags(tags) {
  form.atmosphere_tags = Array.from(new Set(tags)).join(",");
}

function addAtmosphereTag(tag) {
  const nextTag = String(tag || "").trim();
  if (!nextTag) return;
  syncAtmosphereTags([...atmosphereTagList.value, nextTag]);
  atmosphereDraft.value = "";
}

function removeAtmosphereTag(tag) {
  syncAtmosphereTags(atmosphereTagList.value.filter((item) => item !== tag));
}

function toggleAtmosphereTag(tag) {
  if (atmosphereTagList.value.includes(tag)) {
    removeAtmosphereTag(tag);
  } else {
    addAtmosphereTag(tag);
  }
}

function addSelectedCharacter() {
  const id = Number(selectedCharacterToAdd.value);
  if (id && !selectedMaterialIds.characterIds.includes(id)) {
    selectedMaterialIds.characterIds.push(id);
  }
  selectedCharacterToAdd.value = "";
}

function removeSelectedCharacter(id) {
  selectedMaterialIds.characterIds = selectedMaterialIds.characterIds.filter((item) => item !== id);
}

function addSelectedAsset() {
  const selected = availableAssets.value.find((item) => item.key === selectedAssetToAdd.value);
  if (selected?.type === "scene" && !selectedMaterialIds.sceneIds.includes(selected.id)) {
    selectedMaterialIds.sceneIds.push(selected.id);
  }
  if (selected?.type === "prop" && !selectedMaterialIds.propIds.includes(selected.id)) {
    selectedMaterialIds.propIds.push(selected.id);
  }
  selectedAssetToAdd.value = "";
}

function removeSelectedAsset(key) {
  const [type, rawId] = key.split("-");
  const id = Number(rawId);
  if (type === "scene") {
    selectedMaterialIds.sceneIds = selectedMaterialIds.sceneIds.filter((item) => item !== id);
  }
  if (type === "prop") {
    selectedMaterialIds.propIds = selectedMaterialIds.propIds.filter((item) => item !== id);
  }
}

async function generateScene() {
  await api.post(`/api/storyboards/${route.params.id}/generate-scene-image`);
  await refresh();
}

async function generateVideo(subStoryboardId, inheritLastFrame = false) {
  await saveBoard();
  const query = [];
  if (subStoryboardId != null) {
    query.push(`sub_storyboard_id=${subStoryboardId}`);
  }
  query.push(`inherit_last_frame=${inheritLastFrame}`);
  await api.post(`/api/storyboards/${route.params.id}/generate-video${query.length ? `?${query.join("&")}` : ""}`);
  await appStore.fetchTasks();
  await refresh();
}

function applyAspectRatio(ratio) {
  resolutionForm.ratio = ratio;
  updateHeightFromRatio();
  form.size = `${resolutionForm.width || 1080}x${resolutionForm.height || 1920}`;
}

function parseResolution(value) {
  const match = String(value || "").match(/^(\d+)\s*[xX*]\s*(\d+)$/);
  return {
    width: match ? Number(match[1]) : 1080,
    height: match ? Number(match[2]) : 1920,
  };
}

function parseRatio(value) {
  const [width, height] = String(value || "9:16").split(":").map(Number);
  return width > 0 && height > 0 ? width / height : 9 / 16;
}

function detectRatio(width, height) {
  const current = width / height;
  const matched = resolutionRatios.find((item) => Math.abs(parseRatio(item.value) - current) < 0.02);
  return matched?.value || "9:16";
}

function syncResolutionForm(value) {
  const { width, height } = parseResolution(value || storyStore.storyDetail?.resolution);
  resolutionForm.width = width;
  resolutionForm.height = height;
  resolutionForm.ratio = detectRatio(width, height);
}

function updateHeightFromRatio() {
  if (!resolutionForm.lockRatio || !resolutionForm.width) return;
  resolutionForm.height = Math.max(1, Math.round(resolutionForm.width / parseRatio(resolutionForm.ratio)));
  form.size = `${resolutionForm.width}x${resolutionForm.height}`;
}

function updateWidthFromRatio() {
  if (!resolutionForm.lockRatio || !resolutionForm.height) return;
  resolutionForm.width = Math.max(1, Math.round(resolutionForm.height * parseRatio(resolutionForm.ratio)));
  form.size = `${resolutionForm.width}x${resolutionForm.height}`;
}

async function setCurrentVersion(versionId) {
  await api.post(`/api/storyboards/video-versions/${versionId}/set-current`);
  await refresh();
}

async function removeStoryboardImage(item) {
  if (!window.confirm("确定删除这个分镜图吗？")) return;
  await api.delete(`/api/storyboards/sub-storyboards/${item.id}`);
  await refresh();
}

async function sendToChat() {
  if (!board.value?.story_id) return;
  await chatStore.sendMessage(board.value.story_id, `请优化这个分镜内容：${board.value.description}`);
}

async function sendMessage(payload) {
  if (!board.value?.story_id) return;
  await chatStore.sendMessage(board.value.story_id, payload);
  await refresh();
}

async function createSession() {
  if (!board.value?.story_id) return;
  const title = window.prompt("请输入会话名称", `新会话 ${new Date().toLocaleTimeString()}`);
  if (!title?.trim()) return;
  await chatStore.createSession(board.value.story_id, {
    title: title.trim(),
    agent_id: storyStore.storyDetail?.agent_id,
  });
}

async function switchSession(sessionId) {
  if (!board.value?.story_id) return;
  await chatStore.fetchMessages(board.value.story_id, sessionId);
}

function backToStoryboardList() {
  if (!board.value?.story_id) {
    router.back();
    return;
  }
  router.push({
    path: `/stories/${board.value.story_id}`,
    query: { tab: "storyboards" },
  });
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

function startResize() {
  if (chatCollapsed.value) return;
  window.addEventListener("mousemove", handleResize);
  window.addEventListener("mouseup", stopResize);
}

function handleResize(event) {
  const nextWidth = window.innerWidth - event.clientX - 28;
  chatWidth.value = Math.max(320, Math.min(nextWidth, 620));
}

function stopResize() {
  window.removeEventListener("mousemove", handleResize);
  window.removeEventListener("mouseup", stopResize);
}

watch(chatCollapsed, (collapsed) => {
  if (collapsed) {
    chatWidth.value = 24;
  } else if (chatWidth.value < 320) {
    chatWidth.value = 380;
  }
});

function formatTime(value) {
  return new Date(value).toLocaleString("zh-CN");
}
</script>
