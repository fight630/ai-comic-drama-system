<template>
  <aside class="chat-shell" :class="{ collapsed }" :style="shellStyle">
    <button class="chat-collapse-handle" @click="$emit('toggle-collapse')">
      {{ collapsed ? "展开" : "折叠" }}
    </button>

    <div v-if="!collapsed" class="chat-resizer" @mousedown.prevent="$emit('start-resize', $event)"></div>

    <div class="chat-panel">
      <div class="chat-header">
        <div class="chat-session-block">
          <div class="eyebrow">Story Session</div>
          <div class="chat-session-row">
            <select v-model="selectedSession" @change="$emit('switch-session', Number(selectedSession))" class="session-select">
              <option v-for="session in sessions" :key="session.id" :value="session.id">
                {{ session.title }}
              </option>
            </select>
            <button class="ghost-button chat-new-button" type="button" @click="$emit('new-session')">新建</button>
          </div>
        </div>
      </div>

      <div ref="messageList" class="chat-messages">
        <article v-for="message in messages" :key="message.id" class="chat-row" :class="message.role">
          <div class="chat-avatar" :class="message.role">
            <span v-if="message.role === 'assistant'">AI</span>
            <span v-else>U</span>
          </div>
          <div class="chat-bubble" :class="message.role">
            <div class="chat-content">{{ message.content || (message.streaming ? "正在生成..." : "") }}</div>
            <button
              v-if="message.role === 'assistant' && allowAppend"
              class="inline-button"
              @click="$emit('append-script', message.id)"
            >
              加入故事脚本
            </button>
          </div>
        </article>
      </div>

      <form class="chat-form" @submit.prevent="submit">
        <textarea
          v-model="draft"
          placeholder="输入问题，或让模型补全角色、分镜和剧情..."
          @keydown.enter="handleEnter"
        />
        <div class="chat-agent-row">
          <select v-model="selectedAgentId" class="session-select">
            <option :value="null">无</option>
            <option v-for="agent in agents" :key="agent.id" :value="agent.id">
              {{ agent.name }}
            </option>
          </select>
          <button class="primary-button chat-send-button" type="submit" :disabled="isStreaming">{{ isStreaming ? "..." : "发送" }}</button>
        </div>
      </form>
    </div>
  </aside>
</template>

<script setup>
import { computed, nextTick, ref, watch } from "vue";

const props = defineProps({
  sessions: {
    type: Array,
    default: () => [],
  },
  messages: {
    type: Array,
    default: () => [],
  },
  agents: {
    type: Array,
    default: () => [],
  },
  activeSessionId: Number,
  allowAppend: Boolean,
  collapsed: Boolean,
  width: {
    type: Number,
    default: 380,
  },
});

const emit = defineEmits(["send", "new-session", "switch-session", "append-script", "toggle-collapse", "start-resize"]);

const draft = ref("");
const messageList = ref(null);
const selectedSession = ref(props.activeSessionId);
const selectedAgentId = ref(null);
const shellStyle = computed(() => ({ width: `${props.width}px` }));
const isStreaming = computed(() => props.messages.some((message) => message.streaming));

watch(
  () => props.activeSessionId,
  (value) => {
    selectedSession.value = value;
    selectedAgentId.value = null;
  },
);

watch(
  () => props.messages,
  async () => {
    await nextTick();
    scrollToBottom();
  },
  { deep: true, immediate: true },
);

function submit() {
  if (!draft.value.trim() || isStreaming.value) return;
  emit("send", {
    content: draft.value,
    agent_id: selectedAgentId.value,
  });
  draft.value = "";
}

function handleEnter(event) {
  if (event.shiftKey) return;
  event.preventDefault();
  submit();
}

function scrollToBottom() {
  if (!messageList.value) return;
  messageList.value.scrollTop = messageList.value.scrollHeight;
}
</script>

<style scoped>
.chat-session-block {
  min-width: 0;
}

.chat-session-row,
.chat-agent-row {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 8px;
  align-items: center;
}

.chat-session-row .session-select,
.chat-agent-row .session-select {
  min-width: 0;
}

.chat-new-button {
  padding: 8px 10px;
  white-space: nowrap;
}

.chat-send-button {
  width: 50px;
  min-width: 50px;
  padding: 10px 0;
  text-align: center;
}
</style>
