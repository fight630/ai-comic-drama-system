<template>
  <AppShell title="智能体管理">
    <template #actions>
      <button class="primary-button" @click="createAgent">新建智能体</button>
    </template>

    <section class="agent-management-layout">
      <div class="panel agent-list-panel">
        <div class="panel-header">
          <h2>智能体列表</h2>
        </div>
        <div class="list-stack agent-list-scroll">
          <article
            v-for="agent in store.agents"
            :key="agent.id"
            class="agent-card agent-list-item"
            :class="{ active: selectedAgentId === agent.id }"
            @click="selectAgent(agent)"
          >
            <button
              class="agent-delete-button"
              type="button"
              title="删除智能体"
              aria-label="删除智能体"
              @click.stop="deleteAgent(agent)"
            >
              X
            </button>
            <div>
              <h2>{{ agent.name }}</h2>
              <div class="muted">{{ agent.model }} · {{ agent.genre }}</div>
            </div>
            <p>{{ agent.writing_style || agent.system_prompt }}</p>
          </article>
        </div>
      </div>

      <div class="panel agent-detail-panel">
        <template v-if="selectedAgentId">
          <div class="panel-header">
            <h2>智能体内容</h2>
            <button class="primary-button" :disabled="saving" @click="saveAgent">{{ saving ? "保存中..." : "保存修改" }}</button>
          </div>

          <div class="agent-form-grid">
            <label class="form-field">
              <span>名称</span>
              <input v-model="agentForm.name" />
            </label>
            <label class="form-field">
              <span>写作风格</span>
              <input v-model="agentForm.writing_style" />
            </label>
            <label class="form-field">
              <span>类型</span>
              <input v-model="agentForm.genre" />
            </label>
          </div>

          <label class="form-field">
            <span>系统提示词</span>
            <textarea v-model="agentForm.system_prompt" rows="8" />
          </label>
          <label class="form-field">
            <span>拆分/执行提示词</span>
            <textarea v-model="agentForm.split_prompt" rows="6" />
          </label>
        </template>
        <div v-else class="empty-panel muted">请选择左侧智能体查看和编辑内容。</div>
      </div>
    </section>
  </AppShell>
</template>

<script setup>
import { onMounted, reactive, ref } from "vue";

import { api } from "../api/client";
import AppShell from "../components/AppShell.vue";
import { useAppStore } from "../stores/app";

const store = useAppStore();
const selectedAgentId = ref(null);
const saving = ref(false);
const agentForm = reactive({
  name: "",
  model: "",
  system_prompt: "",
  writing_style: "",
  genre: "",
  split_prompt: "",
});

onMounted(async () => {
  await store.fetchAgents();
  if (store.agents[0]) {
    selectAgent(store.agents[0]);
  }
});

function selectAgent(agent) {
  selectedAgentId.value = agent.id;
  Object.assign(agentForm, {
    name: agent.name,
    model: agent.model,
    system_prompt: agent.system_prompt,
    writing_style: agent.writing_style,
    genre: agent.genre,
    split_prompt: agent.split_prompt,
  });
}

async function createAgent() {
  const agent = await api.post("/api/agents", {
    name: `新智能体 ${store.agents.length + 1}`,
    model: "gpt-4.1-mini",
    system_prompt: "负责补充剧情、角色、场景或分镜。",
    writing_style: "高信息密度",
    genre: "漫剧",
    split_prompt: "按可执行步骤输出。",
  });
  await store.fetchAgents();
  selectAgent(agent);
}

async function saveAgent() {
  if (!selectedAgentId.value) return;
  saving.value = true;
  try {
    const agent = await api.put(`/api/agents/${selectedAgentId.value}`, agentForm);
    await store.fetchAgents();
    selectAgent(agent);
  } finally {
    saving.value = false;
  }
}

async function deleteAgent(agent) {
  if (!window.confirm(`确定删除智能体「${agent.name}」吗？`)) return;
  await api.delete(`/api/agents/${agent.id}`);
  await store.fetchAgents();
  if (selectedAgentId.value === agent.id) {
    const nextAgent = store.agents[0];
    selectedAgentId.value = null;
    if (nextAgent) {
      selectAgent(nextAgent);
    }
  }
}
</script>

<style scoped>
.agent-list-item {
  position: relative;
  padding-right: 48px;
}

.agent-delete-button {
  position: absolute;
  top: 12px;
  right: 12px;
  width: 28px;
  height: 28px;
  padding: 0;
  border: 1px solid var(--line);
  border-radius: 999px;
  background: #fff;
  color: #64748b;
  cursor: pointer;
  font-size: 12px;
  line-height: 1;
}

.agent-delete-button:hover {
  color: #b91c1c;
  border-color: rgba(185, 28, 28, 0.32);
  background: #fee2e2;
}
</style>
