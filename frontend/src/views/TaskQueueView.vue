<template>
  <AppShell title="任务队列">
    <section class="panel">
      <div class="panel-header">
        <h2>全局串行任务</h2>
        <button class="secondary-button" @click="store.fetchTasks()">刷新</button>
      </div>
      <table class="task-table">
        <thead>
          <tr>
            <th>ID</th>
            <th>故事</th>
            <th>分镜</th>
            <th>类型</th>
            <th>对象</th>
            <th>状态</th>
            <th>工作流</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="task in store.tasks" :key="task.id">
            <td>{{ task.id }}</td>
            <td>{{ task.story_id }}</td>
            <td>{{ task.storyboard_id || "-" }}</td>
            <td>{{ task.task_type }}</td>
            <td>{{ task.target_name }}</td>
            <td>{{ statusLabel(task.status) }}</td>
            <td>{{ task.workflow_type || "-" }}</td>
          </tr>
        </tbody>
      </table>
    </section>
  </AppShell>
</template>

<script setup>
import { onMounted } from "vue";

import AppShell from "../components/AppShell.vue";
import { useAppStore } from "../stores/app";
import { statusLabel } from "../utils/status";

const store = useAppStore();

onMounted(() => {
  store.fetchTasks();
});
</script>
