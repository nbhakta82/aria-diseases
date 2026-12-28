<script setup>
// ARIA's window over the page (.modal-xl or .modal-lg), with the browser's own <dialog>: Escape closes it, and the focus returns to the button
import { onMounted, ref } from 'vue'
defineProps({ title: { type: String, required: true }, size: { type: String, default: 'xl' } })
const emit = defineEmits(['close'])
const box = ref(null)
// The window itself takes the focus, as Bootstrap does: no ring on the close button
onMounted(() => { if (box.value.showModal) box.value.showModal(); else box.value.setAttribute('open', ''); box.value.focus() })
const close = () => { if (box.value.close) box.value.close(); else emit('close') }
</script>
<template>
  <dialog ref="box" tabindex="-1" class="window" :class="`window-${size}`" :aria-label="title" @close="emit('close')" @click.self="close">
    <div class="window-head"><h2>{{ title }}</h2><button type="button" class="btn-close" aria-label="Close" @click="close"></button></div>
    <div class="window-body"><slot /></div>
    <div class="window-foot"><slot name="foot" :close="close"><button type="button" class="btn btn-sm btn-primary" @click="close">OK</button></slot></div>
  </dialog>
</template>
<style scoped>
.ag-dis dialog.window-xl { width: min(1140px, calc(100vw - 1rem)); } .ag-dis dialog.window-lg { width: min(800px, calc(100vw - 1rem)); }
</style>
