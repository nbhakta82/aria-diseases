<script setup>
/* The decision tree of a stratum, drawn from the data as ARIA draws its trees. Each plan is a link. */
import { computed, h } from 'vue'
import { useRouter } from 'vue-router'
import { drawTree, layoutTree, pathOf, TCS } from '../engine/tree.js'
const props = defineProps({ rows: { type: Array, required: true }, tree: { type: Object, required: true }, label: { type: String, required: true }, explains: { type: Boolean, default: false } })
const emit = defineEmits(['explain'])
const router = useRouter()
const layout = computed(() => layoutTree(props.rows, props.tree.columns, { root: props.tree.root }))
const to = (r) => ({ name: 'disease-treatment', params: { id: r.plan, course: '' }, query: router.currentRoute.value.query })
// A normal click stays in the app; with Ctrl, Cmd or Shift the browser opens a new tab as for any link
const follow = (e, r) => { if (e.ctrlKey || e.metaKey || e.shiftKey) return; e.preventDefault(); router.push(to(r)) }
const says = (r) => `${r.plan}. ${pathOf(r, props.tree.columns)}. Total care survival group: ${TCS[r.TCS]?.[0] || 'not assigned'}`
const link = (r) => ({ tag: 'a', attrs: { href: router.resolve(to(r)).href, 'aria-label': says(r), class: 'plan', onClick: (e) => follow(e, r) } })
const open = (e) => { if (e.type === 'click' || e.key === 'Enter' || e.key === ' ') { e.preventDefault(); emit('explain') } }
const define = computed(() => (props.explains ? { class: 'define', role: 'button', tabindex: 0, 'aria-haspopup': 'dialog', 'aria-label': 'TCS: what the survival groups mean', onClick: open, onKeydown: open } : null))
const node = (n) => (typeof n === 'object' ? h(n.tag, n.attrs, n.children.map(node)) : n)
const Drawing = () => node(drawTree(layout.value, { label: props.label, plan: link, define: define.value, says }))
</script>
<template>
  <div class="tree table-scroll" tabindex="0" role="region" :aria-label="label"><Drawing /></div>
</template>
<style scoped>
.tree { margin: 0; } .tree :deep(svg) { display: block; width: 100%; height: auto; } /* Beside the dark panel of a tablet the words of a tree would be too small: it keeps its size and scrolls */
@media screen and (max-width: 1199.98px) { .tree :deep(svg) { min-width: 60rem; } }
/* ARIA underlines every link; the boxes of its trees are not underlined */
.tree :deep(a.plan) { text-decoration: none !important; cursor: pointer; }
.tree :deep(a.plan:hover rect) { stroke: #491367; stroke-width: 2; }
.tree :deep(a.plan:focus-visible), .tree :deep(.define:focus-visible) { outline: none; }
.tree :deep(a.plan:focus-visible rect) { stroke: #491367; stroke-width: 4; }
.tree :deep(.define) { cursor: pointer; } .tree :deep(.define:focus-visible) { fill: #491367; font-weight: 800; }
</style>
