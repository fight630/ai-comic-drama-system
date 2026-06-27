<template>
  <AppShell title="系统设置">
    <template #actions>
      <button class="primary-button" @click="save">保存设置</button>
    </template>

    <div class="settings-stack">
      <section class="panel settings-section">
        <div class="panel-header">
          <div>
            <p class="eyebrow">LLM</p>
            <h2>大模型设置</h2>
          </div>
        </div>
        <div class="settings-grid">
          <label class="form-field">
            <span>名称</span>
            <input v-model="settingsForm.llm_provider_name" placeholder="例如 OpenAI / DeepSeek / 通义千问" />
          </label>
          <label class="form-field">
            <span>地址</span>
            <input v-model="settingsForm.llm_base_url" placeholder="https://api.example.com/v1" />
          </label>
          <label class="form-field">
            <span>大模型名</span>
            <input v-model="settingsForm.llm_model" placeholder="例如 gpt-4.1 / deepseek-chat / qwen-plus" />
          </label>
          <label class="form-field">
            <span>密钥信息</span>
            <input v-model="settingsForm.llm_api_key" type="password" autocomplete="off" placeholder="API Key" />
          </label>
          <div class="form-field llm-test-field">
            <span>连通测试</span>
            <button class="secondary-button" :disabled="testingLlm" @click="testLlm">
              {{ testingLlm ? "测试中..." : "测试大模型" }}
            </button>
            <div v-if="llmTestResult.message" class="muted" :class="llmTestResult.ok ? 'test-success' : 'test-error'">
              {{ llmTestResult.message }}
            </div>
          </div>
        </div>
      </section>

      <section class="panel settings-section">
        <div class="panel-header">
          <div>
            <p class="eyebrow">ComfyUI</p>
            <h2>ComfyUI 设置</h2>
          </div>
        </div>
        <div class="settings-grid">
          <label class="form-field">
            <span>ComfyUI 地址</span>
            <input v-model="settingsForm.comfyui_base_url" placeholder="http://127.0.0.1:8188" />
          </label>
        </div>
      </section>

      <section class="panel settings-section">
        <div class="panel-header">
          <div>
            <p class="eyebrow">System</p>
            <h2>系统路径</h2>
          </div>
        </div>
        <div class="settings-grid">
          <label class="form-field">
            <span>默认输出目录</span>
            <input v-model="settingsForm.default_output_dir" />
          </label>
          <label class="form-field">
            <span>默认缩略图目录</span>
            <input v-model="settingsForm.default_thumb_dir" />
          </label>
          <label class="form-field">
            <span>数据库路径</span>
            <input v-model="settingsForm.database_path" />
          </label>
        </div>
      </section>
    </div>
  </AppShell>
</template>

<script setup>
import { onMounted, ref } from "vue";

import { api } from "../api/client";
import AppShell from "../components/AppShell.vue";
import { useAppStore } from "../stores/app";

const store = useAppStore();

const knownSettingKeys = [
  "llm_provider_name",
  "llm_base_url",
  "llm_model",
  "llm_api_key",
  "llm_timeout",
  "comfyui_base_url",
  "default_output_dir",
  "default_thumb_dir",
  "database_path",
];

const defaultSettings = {
  llm_provider_name: "",
  llm_base_url: "",
  llm_model: "gpt-4.1",
  llm_api_key: "",
  llm_timeout: "60",
  comfyui_base_url: "",
  default_output_dir: "",
  default_thumb_dir: "",
  database_path: "",
};

const settingsForm = ref({ ...defaultSettings });
const passthroughSettings = ref([]);
const testingLlm = ref(false);
const llmTestResult = ref({ ok: false, message: "" });

onMounted(async () => {
  await store.fetchSettings();
  const nextForm = { ...defaultSettings };
  passthroughSettings.value = [];

  for (const item of store.settings) {
    if (knownSettingKeys.includes(item.key)) {
      nextForm[item.key] = item.value;
    } else {
      passthroughSettings.value.push({ ...item });
    }
  }

  settingsForm.value = nextForm;
});

async function save() {
  const payload = [
    ...knownSettingKeys.map((key) => ({ key, value: settingsForm.value[key] ?? "" })),
    ...passthroughSettings.value,
  ];
  await api.put("/api/settings", payload);
  await store.fetchSettings();
}

async function testLlm() {
  testingLlm.value = true;
  llmTestResult.value = { ok: false, message: "" };
  try {
    const payload = [
      ...knownSettingKeys.map((key) => ({ key, value: settingsForm.value[key] ?? "" })),
      ...passthroughSettings.value,
    ];
    llmTestResult.value = await api.post("/api/settings/test-llm", payload);
  } catch (error) {
    llmTestResult.value = { ok: false, message: error.message || "测试失败" };
  } finally {
    testingLlm.value = false;
  }
}
</script>

<style scoped>
.settings-stack {
  display: flex;
  flex-direction: column;
  gap: 18px;
  min-height: 0;
  overflow: auto;
  padding-right: 4px;
}

.settings-section {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.settings-section h2,
.settings-section .eyebrow {
  margin: 0;
}

.llm-test-field {
  justify-content: end;
}

.test-success {
  color: var(--mint);
}

.test-error {
  color: var(--coral);
}
</style>
