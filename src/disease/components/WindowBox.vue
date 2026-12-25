<script setup>
// ARIA's window over the page (.modal-xl), with the browser's own <dialog>: Escape closes it, and the focus returns to the button
import { onMounted, ref } from 'vue'
defineProps({ title: { type: String, required: true } })
const emit = defineEmits(['close'])
const box = ref(null)
onMounted(() => { if (box.value.showModal) box.value.showModal(); else box.value.setAttribute('open', '') })
const close = () => { if (box.value.close) box.value.close(); else emit('close') }
</script>
<template>
  <dialog ref="box" class="window" :aria-label="title" @close="emit('close')" @click.self="close">
    <div class="d-flex justify-content-between"><h2>{{ title }}</h2><button type="button" class="btn-close" aria-label="Close" @click="close"></button></div>
    <slot />
    <p class="text-end mb-0"><button type="button" class="btn btn-primary" @click="close">OK</button></p>
  </dialog>
</template>
<style scoped>
.ag-dis dialog.window { width: min(1140px, calc(100vw - 2rem)); }
</style>
