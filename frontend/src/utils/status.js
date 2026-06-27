const STATUS_LABELS = {
  draft: "草稿",
  ready: "就绪",
  pending: "待处理",
  queued: "排队中",
  running: "运行中",
  completed: "已完成",
  failed: "失败",
  idle: "空闲",
  scripting: "脚本生成中",
};

export function statusLabel(value) {
  return STATUS_LABELS[value] || value || "-";
}
