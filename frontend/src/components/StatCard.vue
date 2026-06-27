<template>
  <article class="stat-card">
    <span class="stat-label">{{ label }}</span>
    <strong class="stat-value">{{ value }}</strong>
    <small class="stat-note">{{ note }}</small>
  </article>
</template>

<script setup>
defineProps({
  label: String,
  value: [String, Number],
  note: String,
});
</script>
