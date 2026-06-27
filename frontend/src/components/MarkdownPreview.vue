<template>
  <article class="markdown-preview" v-html="renderedHtml"></article>
</template>

<script setup>
import { computed } from "vue";

const props = defineProps({
  source: {
    type: String,
    default: "",
  },
});

function escapeHtml(value) {
  return value
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function renderInline(value) {
  return value
    .replace(/`([^`]+)`/g, "<code>$1</code>")
    .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
    .replace(/\*([^*]+)\*/g, "<em>$1</em>");
}

function renderMarkdown(source) {
  const escaped = escapeHtml(source || "");
  const lines = escaped.split(/\r?\n/);
  const html = [];
  let inList = false;

  const closeListIfNeeded = () => {
    if (inList) {
      html.push("</ul>");
      inList = false;
    }
  };

  lines.forEach((line) => {
    if (!line.trim()) {
      closeListIfNeeded();
      return;
    }

    if (line.startsWith("### ")) {
      closeListIfNeeded();
      html.push(`<h3>${renderInline(line.slice(4))}</h3>`);
      return;
    }

    if (line.startsWith("## ")) {
      closeListIfNeeded();
      html.push(`<h2>${renderInline(line.slice(3))}</h2>`);
      return;
    }

    if (line.startsWith("# ")) {
      closeListIfNeeded();
      html.push(`<h1>${renderInline(line.slice(2))}</h1>`);
      return;
    }

    if (line.startsWith("- ")) {
      if (!inList) {
        html.push("<ul>");
        inList = true;
      }
      html.push(`<li>${renderInline(line.slice(2))}</li>`);
      return;
    }

    if (line.startsWith("> ")) {
      closeListIfNeeded();
      html.push(`<blockquote>${renderInline(line.slice(2))}</blockquote>`);
      return;
    }

    closeListIfNeeded();
    html.push(`<p>${renderInline(line)}</p>`);
  });

  closeListIfNeeded();
  return html.join("");
}

const renderedHtml = computed(() => renderMarkdown(props.source));
</script>
