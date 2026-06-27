<template>
  <div class="shell">
    <aside class="sidebar">
      <div class="brand">
        <div class="brand-mark">A</div>
        <div>
          <div class="brand-title">AI 漫剧</div>
          <div class="brand-subtitle">自动化生成系统</div>
        </div>
      </div>
      <nav class="nav">
        <RouterLink v-for="item in items" :key="item.to" :to="item.to" class="nav-link">
          <span class="nav-icon" v-html="item.icon"></span>
          <span class="nav-label">{{ item.label }}</span>
        </RouterLink>
      </nav>
    </aside>
    <main class="page">
      <header class="topbar">
        <div class="topbar-title">
          <slot name="title-prefix" />
          <h1>{{ title }}</h1>
        </div>
        <slot name="actions" />
      </header>
      <section class="content">
        <slot />
      </section>
    </main>
  </div>
</template>

<script setup>
const props = defineProps({
  title: {
    type: String,
    required: true,
  },
});

const items = [
  {
    label: "仪表盘",
    to: "/dashboard",
    icon: '<svg viewBox="0 0 24 24"><path d="M4 13h7V4H4v9Zm0 7h7v-5H4v5Zm9 0h7v-9h-7v9Zm0-16v5h7V4h-7Z"/></svg>',
  },
  {
    label: "故事管理",
    to: "/stories",
    icon: '<svg viewBox="0 0 24 24"><path d="M5 4.5A2.5 2.5 0 0 1 7.5 2H19v17.5A2.5 2.5 0 0 1 16.5 22h-9A2.5 2.5 0 0 1 5 19.5v-15ZM7.5 4a.5.5 0 0 0-.5.5V17c.16-.03.33-.05.5-.05H17V4H7.5ZM7 19.5c0 .28.22.5.5.5h9a.5.5 0 0 0 .5-.5V19H7.5a.5.5 0 0 0-.5.5ZM9 7h6v2H9V7Zm0 4h5v2H9v-2Z"/></svg>',
  },
  {
    label: "素材库",
    to: "/assets",
    icon: '<svg viewBox="0 0 24 24"><path d="M4 5.5A2.5 2.5 0 0 1 6.5 3h11A2.5 2.5 0 0 1 20 5.5v13a2.5 2.5 0 0 1-2.5 2.5h-11A2.5 2.5 0 0 1 4 18.5v-13ZM6.5 5a.5.5 0 0 0-.5.5v8.09l2.3-2.3a1 1 0 0 1 1.4 0l2.05 2.04 3.55-3.54a1 1 0 0 1 1.4 0L18 11.09V5.5a.5.5 0 0 0-.5-.5h-11ZM18 13.91l-2-2-3.55 3.55a1 1 0 0 1-1.4 0L9 13.41l-3 3v2.09c0 .28.22.5.5.5h11a.5.5 0 0 0 .5-.5v-4.59ZM9 8a1.5 1.5 0 1 1 3 0 1.5 1.5 0 0 1-3 0Z"/></svg>',
  },
  {
    label: "智能体管理",
    to: "/agents",
    icon: '<svg viewBox="0 0 24 24"><path d="M11 2h2v3h3a3 3 0 0 1 3 3v8a3 3 0 0 1-3 3H8a3 3 0 0 1-3-3V8a3 3 0 0 1 3-3h3V2ZM8 7a1 1 0 0 0-1 1v8a1 1 0 0 0 1 1h8a1 1 0 0 0 1-1V8a1 1 0 0 0-1-1H8Zm1 4a1.5 1.5 0 1 1 3 0 1.5 1.5 0 0 1-3 0Zm5 0a1.5 1.5 0 1 1 3 0 1.5 1.5 0 0 1-3 0Zm-5 4h6v2H9v-2ZM2 10h2v4H2v-4Zm18 0h2v4h-2v-4Z"/></svg>',
  },
  {
    label: "任务队列",
    to: "/tasks",
    icon: '<svg viewBox="0 0 24 24"><path d="M7 3h10a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2Zm0 2v14h10V5H7Zm2 3h6v2H9V8Zm0 4h6v2H9v-2Zm0 4h4v2H9v-2Z"/></svg>',
  },
  {
    label: "系统设置",
    to: "/settings",
    icon: '<svg viewBox="0 0 24 24"><path d="M19.43 12.98c.04-.32.07-.65.07-.98s-.02-.66-.07-.98l2.11-1.65-2-3.46-2.49 1a7.32 7.32 0 0 0-1.69-.98L15 3h-4l-.36 2.93c-.6.24-1.17.57-1.69.98l-2.49-1-2 3.46 2.11 1.65a7.9 7.9 0 0 0-.07.98c0 .33.02.66.07.98l-2.11 1.65 2 3.46 2.49-1c.52.4 1.08.73 1.69.98L11 21h4l.36-2.93c.6-.24 1.17-.57 1.69-.98l2.49 1 2-3.46-2.11-1.65ZM12 15.5A3.5 3.5 0 1 1 12 8a3.5 3.5 0 0 1 0 7.5Z"/></svg>',
  },
];
</script>
