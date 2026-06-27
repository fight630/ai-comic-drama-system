<template>
  <div v-if="visible" class="lightbox-overlay" @click.self="$emit('close')">
    <section class="lightbox-panel" @wheel.prevent="handleWheel">
      <header class="lightbox-header">
        <div>
          <div class="eyebrow">Preview</div>
          <h3>{{ currentImage.title || title }}</h3>
        </div>
        <div class="inline-actions">
          <button class="secondary-button" :disabled="imageList.length <= 1" @click="previousImage">上一张</button>
          <button class="secondary-button" :disabled="imageList.length <= 1" @click="nextImage">下一张</button>
          <button class="secondary-button" @click="resetZoom">还原</button>
          <button class="primary-button" @click="$emit('close')">关闭</button>
        </div>
      </header>

      <div class="lightbox-stage">
        <button class="lightbox-nav lightbox-nav-prev" :disabled="imageList.length <= 1" @click="previousImage">&lt;</button>
        <img
          v-if="currentImage.src"
          :src="currentImage.src"
          :alt="currentImage.title || title"
          class="lightbox-image"
          :style="{ transform: `scale(${scale})` }"
        />
        <button class="lightbox-nav lightbox-nav-next" :disabled="imageList.length <= 1" @click="nextImage">&gt;</button>
      </div>

      <div v-if="imageList.length > 1" class="lightbox-strip">
        <button
          v-for="(image, index) in imageList"
          :key="`${image.src}-${index}`"
          class="lightbox-strip-item"
          :class="{ active: index === activeIndex }"
          @click="selectImage(index)"
        >
          <img :src="image.src" :alt="image.title" />
        </button>
      </div>
    </section>
  </div>
</template>

<script setup>
import { computed, ref, watch } from "vue";

const props = defineProps({
  visible: Boolean,
  src: {
    type: String,
    default: "",
  },
  title: {
    type: String,
    default: "",
  },
  images: {
    type: Array,
    default: () => [],
  },
  initialIndex: {
    type: Number,
    default: 0,
  },
});

defineEmits(["close"]);

const scale = ref(1);
const activeIndex = ref(0);
const imageList = computed(() => {
  if (props.images.length) {
    return props.images.filter((item) => item?.src);
  }
  return props.src ? [{ src: props.src, title: props.title }] : [];
});
const currentImage = computed(() => imageList.value[activeIndex.value] || { src: props.src, title: props.title });

watch(
  () => [props.visible, props.initialIndex, imageList.value.length],
  ([visible]) => {
    if (visible) {
      activeIndex.value = Math.min(Math.max(props.initialIndex, 0), Math.max(imageList.value.length - 1, 0));
      scale.value = 1;
    }
  },
  { immediate: true },
);

function selectImage(index) {
  activeIndex.value = index;
  scale.value = 1;
}

function previousImage() {
  if (imageList.value.length <= 1) return;
  activeIndex.value = (activeIndex.value - 1 + imageList.value.length) % imageList.value.length;
  scale.value = 1;
}

function nextImage() {
  if (imageList.value.length <= 1) return;
  activeIndex.value = (activeIndex.value + 1) % imageList.value.length;
  scale.value = 1;
}

function handleWheel(event) {
  const delta = event.deltaY > 0 ? -0.12 : 0.12;
  scale.value = Math.max(0.25, Math.min(scale.value + delta, 5));
}

function resetZoom() {
  scale.value = 1;
}
</script>
