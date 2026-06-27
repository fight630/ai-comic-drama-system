<template>
  <AppShell :title="story?.name || '故事详情'">
    <template #actions>
      <div class="inline-actions">
        <button class="secondary-button" :disabled="!!activeAction" @click="runAction('generate-storyboards')">生成分镜</button>
        <button class="secondary-button" :disabled="!!activeAction" @click="runAction('extract-characters')">提取角色</button>
        <button class="secondary-button" :disabled="!!activeAction" @click="runAction('extract-assets')">提取场景道具</button>
      </div>
    </template>

    <template v-if="story">
      <section class="story-detail-layout" :class="{ collapsed: chatCollapsed }">
        <div class="story-detail-main">
          <div class="tab-bar">
            <button
              v-for="tab in tabs"
              :key="tab"
              class="tab-button"
              :class="{ active: activeTab === tab }"
              @click="activeTab = tab"
            >
              {{ tab }}
            </button>
          </div>

          <div v-if="activeTab === '故事脚本'" class="story-script-tab">
            <section class="story-script-summary">
              <section class="hero-card hero-card-compact story-hero-card">
                <div class="story-hero-main">
                  <div class="story-cover-panel">
                    <button
                      v-if="story.cover_image_path"
                      class="story-cover-thumb"
                      @click="openImagePreview([{ src: story.cover_image_path, title: story.name }])"
                    >
                      <img :src="story.cover_image_path" :alt="story.name" />
                    </button>
                    <div v-else class="story-cover-empty">无封面</div>

                    <div class="story-cover-actions">
                      <input ref="coverInput" type="file" accept="image/*" class="hidden-input" @change="uploadCover" />
                      <button class="secondary-button story-cover-upload" :disabled="uploadingCover" @click="triggerCoverUpload">
                        {{ uploadingCover ? "上传中..." : "上传" }}
                      </button>
                    </div>
                  </div>

                  <div class="hero-main story-hero-text">
                    <span class="tag">{{ statusLabel(story.status) }}</span>
                    <div v-if="scriptEditMode" class="story-meta-editor">
                      <label class="form-field story-description-field">
                        <span>故事简介</span>
                        <textarea v-model="storyMetaForm.description" />
                      </label>
                      <div class="story-resolution-grid">
                        <label class="form-field">
                          <span>宽度</span>
                          <input v-model.number="storyMetaForm.resolutionWidth" type="number" min="1" @input="updateHeightFromRatio" />
                        </label>
                        <label class="form-field">
                          <span>高度</span>
                          <input v-model.number="storyMetaForm.resolutionHeight" type="number" min="1" @input="updateWidthFromRatio" />
                        </label>
                        <label class="form-field">
                          <span>比例</span>
                          <select v-model="storyMetaForm.ratio">
                            <option v-for="ratio in resolutionRatios" :key="ratio.value" :value="ratio.value">
                              {{ ratio.label }}
                            </option>
                          </select>
                        </label>
                        <label class="form-field">
                          <span>默认帧数</span>
                          <input v-model.number="storyMetaForm.frame_rate" type="number" min="1" />
                        </label>
                        <label class="inherit-toggle resolution-lock-toggle">
                          <input v-model="storyMetaForm.lockRatio" type="checkbox" />
                          <span>锁定宽高</span>
                        </label>
                      </div>
                    </div>
                    <p v-else>{{ story.description || "暂无简介" }}</p>
                    <div class="story-note">备注：{{ story.notes || "无" }}</div>
                  </div>
                </div>

                <div class="hero-meta story-hero-meta">
                  <span>分辨率 {{ story.resolution }}</span>
                  <span>默认帧数 {{ story.frame_rate }} fps</span>
                  <span>创建 {{ formatTime(story.created_at) }}</span>
                  <span>更新时间 {{ formatTime(story.updated_at) }}</span>
                </div>
              </section>

              <div class="card-grid card-grid-compact">
                <StatCard class="stat-card-compact" label="已完成分镜" :value="completedCount" note="状态为 completed" />
                <StatCard class="stat-card-compact" label="未完成分镜" :value="pendingCount" note="待完善或待生成" />
                <StatCard class="stat-card-compact" label="角色数量" :value="story.characters.length" note="当前故事人物" />
                <StatCard class="stat-card-compact" label="场景道具" :value="story.scenes.length + story.props.length" note="场景与道具总数" />
              </div>
            </section>

            <div class="panel story-script-panel">
              <div class="panel-header">
                <h2>故事脚本</h2>
                <div class="inline-actions">
                  <button class="secondary-button" @click="scriptEditMode = !scriptEditMode">
                    {{ scriptEditMode ? "完成编辑" : "编辑模式" }}
                  </button>
                  <button class="secondary-button" @click="saveStory">保存</button>
                  <button class="secondary-button" @click="sendScriptContext">发送到问答区</button>
                </div>
              </div>
              <div class="script-workspace" :class="{ 'script-workspace-editing': scriptEditMode }">
                <textarea v-if="scriptEditMode" v-model="editableScript" class="script-editor" />
                <div class="script-preview-panel">
                  <MarkdownPreview :source="editableScript" />
                </div>
              </div>
            </div>
          </div>

          <div v-else-if="activeTab === '角色设定'" class="panel table-panel">
            <div class="panel-header">
              <h2>角色列表</h2>
              <div class="inline-actions">
                <button class="secondary-button" @click="addCharacter">新增角色</button>
              </div>
            </div>
            <div class="table-scroll">
              <table class="data-table">
              <thead>
                <tr>
                  <th>缩略图</th>
                  <th>姓名</th>
                  <th>性别</th>
                  <th>年龄</th>
                  <th>性格描述</th>
                  <th>出场分镜</th>
                  <th>操作</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="character in story.characters" :key="character.id">
                  <td>
                    <button
                      v-if="character.image_path"
                      class="thumb-slot"
                      @click="openImagePreview(characterImages, characterImages.findIndex((item) => item.id === character.id))"
                    >
                      <img :src="character.image_path" alt="" />
                    </button>
                    <span v-else class="thumb-empty">无图</span>
                  </td>
                  <td>{{ character.name }}</td>
                  <td>{{ character.gender || "-" }}</td>
                  <td>{{ character.age || "-" }}</td>
                  <td>{{ character.personality || "-" }}</td>
                  <td>{{ character.storyboard_refs || "-" }}</td>
                  <td>
                    <div class="inline-actions">
                      <button class="secondary-button" @click="showAssetDetail('character', character.id)">详情</button>
                      <button class="secondary-button" @click="generateCharacterImage(character.id)">生成角色图</button>
                    </div>
                  </td>
                </tr>
              </tbody>
              </table>
            </div>
          </div>

          <div v-else-if="activeTab === '场景与道具'" class="panel table-panel">
            <div class="panel-header">
              <h2>场景与道具</h2>
              <div class="inline-actions">
                <button class="secondary-button" @click="addScene">新增场景</button>
                <button class="secondary-button" @click="addProp">新增道具</button>
              </div>
            </div>
            <div class="table-scroll">
              <table class="data-table">
              <thead>
                <tr>
                  <th>缩略图</th>
                  <th>名称</th>
                  <th>描述</th>
                  <th>类型</th>
                  <th>操作</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="scene in story.scenes" :key="`scene-${scene.id}`">
                  <td>
                    <button
                      v-if="scene.image_path"
                      class="thumb-slot"
                      @click="openImagePreview(assetImages, assetImages.findIndex((item) => item.id === `scene-${scene.id}`))"
                    >
                      <img :src="scene.image_path" alt="" />
                    </button>
                    <span v-else class="thumb-empty">无图</span>
                  </td>
                  <td>{{ scene.name }}</td>
                  <td>{{ scene.description || "-" }}</td>
                  <td>场景</td>
                  <td>
                    <div class="inline-actions">
                      <button class="secondary-button" @click="showAssetDetail('scene', scene.id)">详情</button>
                      <button class="secondary-button" @click="generateSceneAsset(scene.id)">生成场景图</button>
                    </div>
                  </td>
                </tr>
                <tr v-for="prop in story.props" :key="`prop-${prop.id}`">
                  <td>
                    <button
                      v-if="prop.image_path"
                      class="thumb-slot"
                      @click="openImagePreview(assetImages, assetImages.findIndex((item) => item.id === `prop-${prop.id}`))"
                    >
                      <img :src="prop.image_path" alt="" />
                    </button>
                    <span v-else class="thumb-empty">无图</span>
                  </td>
                  <td>{{ prop.name }}</td>
                  <td>{{ prop.description || "-" }}</td>
                  <td>道具</td>
                  <td>
                    <div class="inline-actions">
                      <button class="secondary-button" @click="showAssetDetail('prop', prop.id)">详情</button>
                      <button class="secondary-button" @click="generatePropAsset(prop.id)">生成道具图</button>
                    </div>
                  </td>
                </tr>
              </tbody>
              </table>
            </div>
          </div>

          <div v-else-if="activeTab === '素材详情'" class="panel asset-detail-panel">
            <div class="panel-header">
              <div class="asset-detail-title-row">
                <button
                  class="storyboard-back-button"
                  type="button"
                  aria-label="返回列表"
                  title="返回列表"
                  @click="backToAssetList"
                >
                  &lt;
                </button>
                <h2>{{ selectedAssetTitle }}</h2>
              </div>
              <div class="inline-actions">
                <button class="secondary-button" @click="generateSelectedAssetImage">生成图片</button>
                <button class="secondary-button" @click="editSelectedAsset">编辑信息</button>
                <button class="secondary-button" :disabled="!selectedAssetImageId" @click="saveSelectedAssetImage">保存选中图</button>
              </div>
            </div>
            <div v-if="selectedAsset" class="asset-detail-layout">
              <aside class="asset-detail-section asset-detail-info">
                <div class="asset-section-header">
                  <h3>基础信息</h3>
                </div>
                <div class="asset-detail-thumb">
                  <img v-if="selectedAsset.image_path" :src="selectedAsset.image_path" alt="" />
                  <span v-else>无图</span>
                </div>
                <dl>
                  <div>
                    <dt>名称</dt>
                    <dd>{{ selectedAsset.name }}</dd>
                  </div>
                  <div>
                    <dt>所属故事</dt>
                    <dd>{{ selectedAsset.story_name || story.name }}</dd>
                  </div>
                  <div v-if="selectedAssetType === 'character'">
                    <dt>性别</dt>
                    <dd>{{ selectedAsset.gender || "-" }}</dd>
                  </div>
                  <div v-if="selectedAssetType === 'character'">
                    <dt>年龄</dt>
                    <dd>{{ selectedAsset.age || "-" }}</dd>
                  </div>
                  <div v-if="selectedAssetType === 'character'">
                    <dt>性格</dt>
                    <dd>{{ selectedAsset.personality || "-" }}</dd>
                  </div>
                  <div>
                    <dt>{{ selectedAssetType === "character" ? "备注" : "描述" }}</dt>
                    <dd>{{ selectedAssetType === "character" ? selectedAsset.appearance || selectedAsset.clothing || "-" : selectedAsset.description || "-" }}</dd>
                  </div>
                  <div>
                    <dt>风格关键词</dt>
                    <dd>{{ selectedAsset.style_keywords || "-" }}</dd>
                  </div>
                </dl>
              </aside>
              <section class="asset-detail-section asset-image-panel">
                <div class="asset-section-header">
                  <h3>生成图片</h3>
                  <span class="muted">{{ selectedAssetImages.length }} 张</span>
                </div>
                <div class="asset-image-gallery">
                  <article
                    v-for="image in selectedAssetImages"
                    :key="image.id"
                    class="asset-image-card"
                    :class="{ active: selectedAssetImageId === image.id }"
                    @click="selectedAssetImageId = image.id"
                  >
                    <img :src="image.image_path" alt="" />
                    <div class="asset-image-card-footer">
                      <span>{{ image.is_selected ? "当前缩略图" : "生成图" }}</span>
                      <div class="inline-actions">
                        <button class="secondary-button asset-card-action" @click.stop="previewAssetImage(image.id)">预览</button>
                        <button class="secondary-button asset-card-action" @click.stop="deleteSelectedAssetImage(image.id)">删除</button>
                      </div>
                    </div>
                  </article>
                  <div v-if="selectedAssetImages.length === 0" class="empty-panel">
                    <span class="muted">暂无生成图片</span>
                  </div>
                </div>
              </section>
            </div>
          </div>

          <div v-else-if="activeTab === '分镜列表'" class="panel table-panel">
            <div class="panel-header">
              <h2>分镜列表</h2>
              <div class="inline-actions">
                <button class="secondary-button" @click="addStoryboard">新增分镜</button>
              </div>
            </div>
            <div class="table-scroll">
              <table class="data-table">
              <thead>
                <tr>
                  <th>缩略图</th>
                  <th>序号</th>
                  <th>名称</th>
                  <th>内容</th>
                  <th>时长</th>
                  <th>状态</th>
                  <th>操作</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="storyboard in story.storyboards" :key="storyboard.id">
                  <td>
                    <button
                      v-if="storyboard.scene_image_path"
                      class="thumb-slot"
                      @click="openImagePreview(storyboardImages, storyboardImages.findIndex((item) => item.id === storyboard.id))"
                    >
                      <img :src="storyboard.scene_image_path" alt="" />
                    </button>
                    <span v-else class="thumb-empty">无图</span>
                  </td>
                  <td>{{ String(storyboard.sequence_number).padStart(2, "0") }}</td>
                  <td>{{ storyboard.title }}</td>
                  <td>{{ storyboard.description }}</td>
                  <td>{{ storyboard.duration }}s</td>
                  <td>{{ statusLabel(storyboard.video_status) }}</td>
                  <td>
                    <div class="inline-actions">
                      <RouterLink class="secondary-button" :to="`/storyboards/${storyboard.id}`">详情</RouterLink>
                    </div>
                  </td>
                </tr>
              </tbody>
              </table>
            </div>
          </div>

          <div v-else class="panel table-panel task-panel">
            <div class="panel-header">
              <h2>任务列表</h2>
            </div>
            <div class="table-scroll">
              <table class="task-table">
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>类型</th>
                    <th>对象</th>
                    <th>状态</th>
                    <th>时间</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="task in story.tasks" :key="task.id">
                    <td>{{ task.id }}</td>
                    <td>{{ task.task_type }}</td>
                    <td>{{ task.target_name }}</td>
                    <td>{{ statusLabel(task.status) }}</td>
                    <td>{{ formatTime(task.created_at) }}</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </div>

        <ChatPanel
          :sessions="story.chat_sessions"
          :messages="chatStore.chatMessages"
          :agents="appStore.agents"
          :active-session-id="chatStore.activeSessionId"
          :allow-append="activeTab === '故事脚本'"
          :collapsed="chatCollapsed"
          :width="chatWidth"
          @send="sendMessage"
          @new-session="createSession"
          @switch-session="switchSession"
          @append-script="appendMessageToScript"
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

      <div v-if="assetDialog.visible" class="modal-overlay">
        <form class="modal-panel" @submit.prevent="submitAssetForm">
          <div class="modal-header">
            <h2>{{ assetDialogTitle }}</h2>
            <button type="button" class="ghost-button" @click="assetDialog.visible = false">关闭</button>
          </div>

          <label class="form-field">
            <span>名称</span>
            <input v-model.trim="assetForm.name" required />
          </label>
          <template v-if="assetDialog.type === 'character'">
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
          <label class="form-field">
            <span>风格关键词</span>
            <input v-model.trim="assetForm.style_keywords" />
          </label>

          <div class="inline-actions modal-actions">
            <button type="button" class="secondary-button" @click="assetDialog.visible = false">取消</button>
            <button class="primary-button">保存</button>
          </div>
        </form>
      </div>

      <div v-if="activeAction" class="fullscreen-wait-overlay">
        <div class="fullscreen-wait-panel">
          <span class="wait-spinner"></span>
          <h2>{{ activeAction.title }}</h2>
          <p>{{ activeAction.message }}</p>
        </div>
      </div>
    </template>
  </AppShell>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from "vue";
import { useRoute } from "vue-router";

import { api } from "../api/client";
import AppShell from "../components/AppShell.vue";
import ChatPanel from "../components/ChatPanel.vue";
import ImageLightbox from "../components/ImageLightbox.vue";
import MarkdownPreview from "../components/MarkdownPreview.vue";
import StatCard from "../components/StatCard.vue";
import { useAppStore } from "../stores/app";
import { useStoryStore } from "../stores/story";
import { useChatStore } from "../stores/chat";
import { statusLabel } from "../utils/status";

const route = useRoute();
const appStore = useAppStore();
const storyStore = useStoryStore();
const chatStore = useChatStore();
const activeTab = ref("故事脚本");
const scriptEditMode = ref(false);
const chatCollapsed = ref(false);
const chatWidth = ref(380);
const editableScript = ref("");
const activeAction = ref(null);
const storyMetaForm = reactive({
  description: "",
  resolutionWidth: 1080,
  resolutionHeight: 1920,
  ratio: "9:16",
  lockRatio: true,
  frame_rate: 24,
});
const uploadingCover = ref(false);
const coverInput = ref(null);
const tabs = ["故事脚本", "角色设定", "场景与道具", "分镜列表", "任务列表"];
const imagePreview = reactive({
  visible: false,
  images: [],
  initialIndex: 0,
});
const selectedAssetType = ref("");
const selectedAssetId = ref(null);
const selectedAssetDetail = ref(null);
const selectedAssetImageId = ref(null);
const assetDialog = reactive({
  visible: false,
  mode: "create",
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
  style_keywords: "",
});

const story = computed(() => storyStore.storyDetail);
const completedCount = computed(() => story.value?.storyboards.filter((item) => item.status === "completed").length ?? 0);
const pendingCount = computed(() => story.value?.storyboards.filter((item) => item.status !== "completed").length ?? 0);
const characterImages = computed(() =>
  (story.value?.characters || [])
    .filter((item) => item.image_path)
    .map((item) => ({ id: item.id, src: item.image_path, title: `${item.name} 角色图` })),
);
const assetImages = computed(() => [
  ...(story.value?.scenes || [])
    .filter((item) => item.image_path)
    .map((item) => ({ id: `scene-${item.id}`, src: item.image_path, title: `${item.name} 场景图` })),
  ...(story.value?.props || [])
    .filter((item) => item.image_path)
    .map((item) => ({ id: `prop-${item.id}`, src: item.image_path, title: `${item.name} 道具图` })),
]);
const storyboardImages = computed(() =>
  (story.value?.storyboards || [])
    .filter((item) => item.scene_image_path)
    .map((item) => ({ id: item.id, src: item.scene_image_path, title: `${item.title} 分镜图` })),
);
const selectedAsset = computed(() => selectedAssetDetail.value);
const selectedAssetImages = computed(() => selectedAsset.value?.images || []);
const selectedAssetTitle = computed(() => {
  if (!selectedAsset.value) return "素材详情";
  const labelMap = { character: "角色详情", scene: "场景详情", prop: "道具详情" };
  return `${labelMap[selectedAssetType.value] || "素材详情"}：${selectedAsset.value.name}`;
});
const assetDialogTitle = computed(() => {
  const action = assetDialog.mode === "edit" ? "编辑" : "新增";
  const labelMap = { character: "角色", scene: "场景", prop: "道具" };
  return `${action}${labelMap[assetDialog.type] || "素材"}`;
});
const queryTabMap = {
  storyboards: "分镜列表",
  characters: "角色设定",
  assets: "场景与道具",
};
const resolutionRatios = [
  { label: "4:3", value: "4:3" },
  { label: "3:4", value: "3:4" },
  { label: "16:9", value: "16:9" },
  { label: "9:16", value: "9:16" },
  { label: "1:1", value: "1:1" },
];

watch(
  () => story.value?.story_script,
  (value) => {
    editableScript.value = value ?? "";
  },
  { immediate: true },
);

watch(
  story,
  (value) => {
    if (!value) return;
    const { width, height } = parseResolution(value.resolution);
    storyMetaForm.description = value.description ?? "";
    storyMetaForm.resolutionWidth = width;
    storyMetaForm.resolutionHeight = height;
    storyMetaForm.ratio = detectRatio(width, height);
    storyMetaForm.frame_rate = value.frame_rate || 24;
  },
  { immediate: true },
);

watch(
  () => storyMetaForm.ratio,
  () => {
    updateHeightFromRatio();
  },
);

watch(
  () => route.query.tab,
  (tab) => {
    const mappedTab = queryTabMap[tab];
    if (mappedTab && tabs.includes(mappedTab)) {
      activeTab.value = mappedTab;
    }
  },
  { immediate: true },
);

watch(
  () => [route.query.assetType, route.query.assetId],
  ([assetType, assetId]) => {
    if (assetType && assetId) {
      showAssetDetail(assetType, Number(assetId));
    }
  },
  { immediate: true },
);

onMounted(async () => {
  await storyStore.fetchStories();
  await appStore.fetchAgents();
  await refresh();
});

onBeforeUnmount(() => {
  window.removeEventListener("mousemove", handleResize);
  window.removeEventListener("mouseup", stopResize);
});

async function refresh() {
  await storyStore.fetchStoryDetail(route.params.id);
  editableScript.value = storyStore.storyDetail?.story_script ?? "";

  // 初始化聊天会话
  const sessions = storyStore.storyDetail?.chat_sessions || [];
  const keepActiveId = chatStore.activeSessionId;
  const defaultSession =
    sessions.find((s) => s.id === keepActiveId) ||
    sessions.find((s) => s.is_default) ||
    sessions[0];
  if (defaultSession?.id) {
    chatStore.setActiveSession(defaultSession.id);
    await chatStore.fetchMessages(route.params.id, defaultSession.id);
  } else {
    chatStore.setActiveSession(null);
    chatStore.chatMessages = [];
  }
}

async function runAction(action) {
  const actionMeta = {
    "generate-storyboards": {
      tab: "分镜列表",
      title: "正在生成分镜",
      message: "正在基于故事脚本生成分镜列表，请稍候。",
    },
    "extract-characters": {
      tab: "角色设定",
      title: "正在提取角色",
      message: "正在基于故事脚本提取人物信息，请稍候。",
    },
    "extract-assets": {
      tab: "场景与道具",
      title: "正在提取场景道具",
      message: "正在基于故事脚本提取场景和道具，请稍候。",
    },
  }[action];
  if (!actionMeta || activeAction.value) return;

  activeTab.value = actionMeta.tab;
  activeAction.value = actionMeta;
  try {
    await api.post(`/api/stories/${route.params.id}/${action}`);
    await refresh();
    await appStore.fetchTasks();
    activeTab.value = actionMeta.tab;
  } finally {
    activeAction.value = null;
  }
}

async function saveStory() {
  await api.put(`/api/stories/${route.params.id}`, {
    name: story.value.name,
    description: storyMetaForm.description,
    resolution: `${storyMetaForm.resolutionWidth || 1080}x${storyMetaForm.resolutionHeight || 1920}`,
    frame_rate: storyMetaForm.frame_rate || 24,
    notes: story.value.notes,
    output_path: story.value.output_path,
    style_tags: story.value.style_tags,
    agent_id: story.value.agent_id,
    status: story.value.status,
    story_script: editableScript.value,
  });
  await refresh();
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

function updateHeightFromRatio() {
  if (!storyMetaForm.lockRatio || !storyMetaForm.resolutionWidth) return;
  storyMetaForm.resolutionHeight = Math.max(1, Math.round(storyMetaForm.resolutionWidth / parseRatio(storyMetaForm.ratio)));
}

function updateWidthFromRatio() {
  if (!storyMetaForm.lockRatio || !storyMetaForm.resolutionHeight) return;
  storyMetaForm.resolutionWidth = Math.max(1, Math.round(storyMetaForm.resolutionHeight * parseRatio(storyMetaForm.ratio)));
}

async function sendScriptContext() {
  await chatStore.sendMessage(route.params.id, `请基于以下故事脚本继续优化：\n${editableScript.value}`);
}

async function sendMessage(payload) {
  await chatStore.sendMessage(route.params.id, payload);
  await refresh();
}

async function createSession() {
  const title = window.prompt("请输入会话名称", `新会话 ${new Date().toLocaleTimeString()}`);
  if (!title?.trim()) return;
  await chatStore.createSession(route.params.id, {
    title: title.trim(),
    agent_id: story.value.agent_id,
  });
}

async function switchSession(sessionId) {
  await chatStore.fetchMessages(route.params.id, sessionId);
}

async function appendMessageToScript(messageId) {
  await chatStore.appendMessageToScript(route.params.id, messageId);
}

async function generateCharacterImage(characterId) {
  await api.post(`/api/stories/${route.params.id}/characters/${characterId}/generate-image`);
  await refresh();
  await appStore.fetchTasks();
}

async function generateSceneAsset(sceneId) {
  await api.post(`/api/stories/${route.params.id}/scenes/${sceneId}/generate-image`);
  await refresh();
  await appStore.fetchTasks();
}

async function generatePropAsset(propId) {
  await api.post(`/api/stories/${route.params.id}/props/${propId}/generate-image`);
  await refresh();
  await appStore.fetchTasks();
}

async function showAssetDetail(type, id) {
  selectedAssetType.value = type;
  selectedAssetId.value = id;
  activeTab.value = "素材详情";
  selectedAssetDetail.value = await api.get(`/api/assets/${type}/${id}`);
  const current = selectedAssetDetail.value.images?.find((item) => item.is_selected);
  selectedAssetImageId.value = current?.id ?? selectedAssetDetail.value.images?.[0]?.id ?? null;
}

function resetAssetForm(type, source = null) {
  assetDialog.type = type;
  assetForm.story_id = Number(route.params.id);
  assetForm.name = source?.name ?? "";
  assetForm.gender = source?.gender ?? "";
  assetForm.age = source?.age ?? "";
  assetForm.personality = source?.personality ?? "";
  assetForm.appearance = source?.appearance ?? "";
  assetForm.description = source?.description ?? "";
  assetForm.style_keywords = source?.style_keywords ?? "";
}

function openAssetCreate(type) {
  assetDialog.mode = "create";
  assetDialog.visible = true;
  resetAssetForm(type);
}

function editSelectedAsset() {
  if (!selectedAsset.value) return;
  assetDialog.mode = "edit";
  assetDialog.visible = true;
  resetAssetForm(selectedAssetType.value, selectedAsset.value);
}

async function submitAssetForm() {
  const payload =
    assetDialog.type === "character"
      ? {
          story_id: assetForm.story_id || null,
          name: assetForm.name,
          gender: assetForm.gender,
          age: assetForm.age,
          personality: assetForm.personality,
          appearance: assetForm.appearance,
          clothing: selectedAsset.value?.clothing || "",
          style_keywords: assetForm.style_keywords,
          storyboard_refs: selectedAsset.value?.storyboard_refs || "",
        }
      : {
          story_id: assetForm.story_id || null,
          name: assetForm.name,
          description: assetForm.description,
          style_keywords: assetForm.style_keywords,
        };

  if (assetDialog.mode === "edit") {
    selectedAssetDetail.value = await api.put(`/api/assets/${selectedAssetType.value}/${selectedAssetId.value}`, payload);
  } else if (assetDialog.type === "character") {
    selectedAssetDetail.value = await api.post("/api/assets/characters", payload);
    selectedAssetType.value = "character";
    selectedAssetId.value = selectedAssetDetail.value.id;
  } else if (assetDialog.type === "scene") {
    selectedAssetDetail.value = await api.post("/api/assets/scenes", payload);
    selectedAssetType.value = "scene";
    selectedAssetId.value = selectedAssetDetail.value.id;
  } else {
    selectedAssetDetail.value = await api.post("/api/assets/props", payload);
    selectedAssetType.value = "prop";
    selectedAssetId.value = selectedAssetDetail.value.id;
  }

  assetDialog.visible = false;
  selectedAssetImageId.value = selectedAssetDetail.value.images?.find((item) => item.is_selected)?.id ?? selectedAssetDetail.value.images?.[0]?.id ?? null;
  activeTab.value = assetDialog.mode === "create" ? (assetDialog.type === "character" ? "角色设定" : "场景与道具") : "素材详情";
  await refresh();
}

async function generateSelectedAssetImage() {
  if (!selectedAssetType.value || !selectedAssetId.value) return;
  selectedAssetDetail.value = await api.post(`/api/assets/${selectedAssetType.value}/${selectedAssetId.value}/generate-image`);
  selectedAssetImageId.value = selectedAssetDetail.value.images?.[0]?.id ?? null;
  await refresh();
  await appStore.fetchTasks();
}

async function saveSelectedAssetImage() {
  if (!selectedAssetType.value || !selectedAssetId.value || !selectedAssetImageId.value) return;
  selectedAssetDetail.value = await api.post(
    `/api/assets/${selectedAssetType.value}/${selectedAssetId.value}/images/${selectedAssetImageId.value}/select`,
  );
  await refresh();
}

async function deleteSelectedAssetImage(imageId) {
  if (!selectedAssetType.value || !selectedAssetId.value) return;
  selectedAssetDetail.value = await api.delete(`/api/assets/${selectedAssetType.value}/${selectedAssetId.value}/images/${imageId}`);
  selectedAssetImageId.value = selectedAssetDetail.value.images?.find((item) => item.is_selected)?.id ?? selectedAssetDetail.value.images?.[0]?.id ?? null;
  await refresh();
}

function previewAssetImage(imageId) {
  const images = selectedAssetImages.value.map((item) => ({
    id: item.id,
    src: item.image_path,
    title: `${selectedAsset.value?.name || "素材"} ${item.is_selected ? "当前缩略图" : "生成图"}`,
  }));
  openImagePreview(images, images.findIndex((item) => item.id === imageId));
}

function backToAssetList() {
  activeTab.value = selectedAssetType.value === "character" ? "角色设定" : "场景与道具";
}

async function addCharacter() {
  openAssetCreate("character");
}

async function addScene() {
  openAssetCreate("scene");
}

async function addProp() {
  openAssetCreate("prop");
}

async function addStoryboard() {
  const name = window.prompt("请输入分镜名称", `新分镜 ${story.value.storyboards.length + 1}`);
  if (!name) return;
  await api.post(`/api/stories/${route.params.id}/storyboards`, {
    title: name,
    description: "",
    duration: 5,
    camera_type: "",
    atmosphere_tags: "",
    frame_rate: story.value.frame_rate || 24,
    size: story.value.resolution,
  });
  await refresh();
}

function triggerCoverUpload() {
  if (coverInput.value) {
    coverInput.value.value = "";
  }
  coverInput.value?.click();
}

async function uploadCover(event) {
  const file = event.target.files?.[0];
  if (!file) return;

  uploadingCover.value = true;
  try {
    const formData = new FormData();
    formData.append("cover", file);
    await api.upload(`/api/stories/${route.params.id}/cover`, formData);
    await refresh();
  } finally {
    uploadingCover.value = false;
    event.target.value = "";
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

<style scoped>
.story-meta-editor {
  display: grid;
  grid-template-columns: minmax(320px, 1fr) minmax(280px, 360px);
  gap: 12px;
  margin-top: 8px;
  width: 100%;
  max-width: 980px;
}

.story-description-field {
  min-height: 150px;
}

.story-description-field textarea {
  height: 100%;
  min-height: 150px;
  resize: none;
}

.story-resolution-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
  align-content: start;
}

.resolution-lock-toggle {
  min-height: 46px;
  align-self: end;
}

.asset-detail-panel {
  overflow: hidden !important;
}

.asset-detail-title-row {
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 0;
}

.asset-detail-title-row h2 {
  margin: 0;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.asset-detail-layout {
  min-height: 0;
  flex: 1;
  display: grid;
  grid-template-columns: minmax(260px, 340px) minmax(0, 1fr);
  gap: 18px;
  overflow: hidden;
}

.asset-detail-section {
  min-height: 0;
  padding: 16px;
  border: 1px solid var(--line);
  border-radius: 18px;
  background: linear-gradient(135deg, rgba(255, 255, 255, 0.86), rgba(248, 251, 255, 0.78));
  box-shadow: 0 12px 32px rgba(37, 99, 235, 0.08);
}

.asset-section-header {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
  margin-bottom: 12px;
}

.asset-section-header h3 {
  margin: 0;
  font-size: 16px;
}

.asset-detail-info {
  overflow: auto;
}

.asset-detail-thumb {
  width: 100%;
  aspect-ratio: 4 / 3;
  border-radius: 16px;
  background: rgba(255, 255, 255, 0.72);
  display: grid;
  place-items: center;
  overflow: hidden;
  color: var(--muted);
}

.asset-detail-thumb img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.asset-detail-info dl {
  margin: 16px 0 0;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.asset-detail-info dt {
  color: var(--muted);
  font-size: 12px;
}

.asset-detail-info dd {
  margin: 4px 0 0;
  line-height: 1.6;
}

.asset-image-gallery {
  min-height: 0;
  height: calc(100% - 34px);
  overflow: auto;
  display: flex;
  align-content: flex-start;
  align-items: flex-start;
  flex-wrap: wrap;
  gap: 14px;
  padding-right: 4px;
}

.asset-image-card {
  position: relative;
  width: 180px;
  padding: 8px;
  border: 2px solid transparent;
  border-radius: 16px;
  background: rgba(255, 255, 255, 0.78);
  cursor: pointer;
  text-align: left;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.asset-image-card.active {
  border-color: var(--accent);
  box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.12);
}

.asset-image-card img {
  width: 100%;
  aspect-ratio: 4 / 3;
  object-fit: cover;
  border-radius: 12px;
  display: block;
}

.asset-image-card-footer {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.asset-image-card-footer span {
  display: block;
  color: var(--muted);
  font-size: 12px;
}

.asset-card-action {
  padding: 6px 10px;
  font-size: 12px;
}

@media (max-width: 900px) {
  .story-meta-editor {
    grid-template-columns: 1fr;
  }

  .asset-detail-layout {
    grid-template-columns: 1fr;
  }
}
</style>
