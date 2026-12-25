<script setup>
/* The decision tree of a stratum, in the look of ARIA's drawings, but drawn from the data. Each plan is a link. */
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { layoutTree, pathOf } from '../engine/tree.js'
const props = defineProps({ rows: { type: Array, required: true }, tree: { type: Object, required: true }, label: { type: String, required: true } })
const TCS = { G: ['Good', '#4b7a2b'], F: ['Favorable', '#e6b026'], M: ['Moderate', '#b0541c'], P: ['Poor', '#c10f3a'] }
const router = useRouter()
const drawing = computed(() => layoutTree(props.rows, props.tree.columns, { root: props.tree.root }))
const color = (r) => TCS[r.TCS]?.[1] || '#dee2e6'
const dark = (r) => !TCS[r.TCS] || r.TCS === 'F'
const to = (r) => ({ name: 'disease-treatment', params: { id: r.plan, course: '' }, query: router.currentRoute.value.query })
// A normal click stays in the app; with Ctrl, Cmd or Shift the browser opens a new tab as for any link
const follow = (e, r) => { if (e.ctrlKey || e.metaKey || e.shiftKey) return; e.preventDefault(); router.push(to(r)) }
const lines = (text) => { const at = text.length > 11 ? text.lastIndexOf(' ', 11) : -1; return at > 0 ? [text.slice(0, at), text.slice(at + 1)] : [text] }
const says = (r) => `${r.plan}. ${pathOf(r, props.tree.columns)}. Total care survival group: ${TCS[r.TCS]?.[0] || 'not assigned'}`
</script>
<template>
  <figure class="tree">
    <div class="table-scroll" tabindex="0" role="region" :aria-label="label">
      <svg :viewBox="`0 0 ${drawing.width} ${drawing.height}`" role="group" :aria-label="label">
        <rect :width="drawing.width" height="32" fill="#dee2e6" />
        <text v-for="h in drawing.heads" :key="h.text" :x="h.x" y="21" class="head">{{ h.text }}</text>
        <polyline v-for="(l, n) in drawing.lines" :key="n" :points="l.map((p) => p.join(',')).join(' ')" class="line" />
        <g v-for="(b, n) in drawing.nodes" :key="n" aria-hidden="true"><rect :x="b.x" :y="b.y" :width="b.w" :height="b.h" rx="8" :class="b.root ? 'root' : 'box'" /><text :x="b.x + b.w / 2" :y="b.y + b.h / 2" class="word"><tspan v-for="(t, k) in lines(b.text)" :key="k" :x="b.x + b.w / 2" :dy="k ? 14 : lines(b.text).length > 1 ? -3 : 4">{{ t }}</tspan></text></g>
        <a v-for="(p, n) in drawing.plans" :key="n" :href="router.resolve(to(p.row)).href" :aria-label="says(p.row)" class="plan" @click="follow($event, p.row)">
          <title>{{ says(p.row) }}</title><rect :x="p.x" :y="p.y" :width="p.w" :height="p.h" rx="8" :fill="color(p.row)" :class="{ pointer: p.row.pointer }" /><text :x="p.x + p.w / 2" :y="p.y + p.h / 2 + 4" :class="{ dark: dark(p.row) }">{{ p.row.plan }}</text>
        </a>
      </svg>
    </div>
    <figcaption class="legend"><strong>TCS:</strong><span v-for="(t, k) in TCS" :key="k"><i :style="{ background: t[1] }"></i>{{ t[0] }}</span><span><i style="background: #dee2e6"></i>Not assigned</span></figcaption>
  </figure>
</template>
<style scoped>
.tree { margin: 0; } svg { display: block; width: 100%; min-width: 46rem; height: auto; background: #fff; }
.head { font-size: .8rem; font-weight: 600; text-anchor: middle; } .line { fill: none; stroke: #6c757d; stroke-width: 1; }
.box { fill: #fff; stroke: #6c757d; } .root { fill: #fef2cf; stroke: #d6a50f; } .word { font-size: .8rem; font-weight: 600; text-anchor: middle; }
.plan { cursor: pointer; } .plan text { fill: #fff; font-size: .8rem; font-weight: 600; text-anchor: middle; } .plan text.dark { fill: #000; } .plan:hover rect { stroke: #491367; stroke-width: 2; } .plan:focus-visible { outline: none; } .plan:focus-visible rect { stroke: #491367; stroke-width: 4; }
.pointer { stroke: #495057; stroke-dasharray: 4 3; }
.legend { display: flex; flex-wrap: wrap; gap: .35rem 1.1rem; margin-top: .75rem; font-size: .9rem; } .legend i { display: inline-block; width: .9rem; height: .9rem; margin-right: .35rem; border-radius: .2rem; vertical-align: -.1rem; }
</style>
