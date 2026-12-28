<script setup>
import RichText from './RichText.vue'
// A long text that the guideline prints across several columns stands once, not in each of them
const spans = (cells) => cells.reduce((out, text, at) => { const last = out.at(-1); if (last && last.text === text && text.length > 40) last.wide++; else out.push({ at, text, wide: 1 }); return out }, [])
// A heading over two or more columns stands once above them
const heads = (cells) => cells.reduce((out, text, at) => { const last = out.at(-1); if (last && text && last.text === text) last.wide++; else out.push({ at, text, wide: 1 }); return out }, [])
defineProps({ blocks: { type: Array, required: true }, level: { type: Number, default: 3 } })
</script>
<template>
  <div class="blocks">
    <template v-for="(b, n) in blocks" :key="n">
      <component :is="`h${level}`" v-if="b.type === 'h'"><RichText :text="b.text" /></component>
      <p v-else-if="b.type === 'p'"><RichText :text="b.text" /></p>
      <p v-else-if="b.type === 'note'" class="s-small s-muted"><RichText :text="b.text" /></p>
      <component :is="b.type" v-else-if="b.type === 'ul' || b.type === 'ol'" class="s-list"><li v-for="(i, k) in b.items" :key="k" :class="`level-${i.level}`"><RichText :text="i.text" /></li></component>
      <figure v-else-if="b.type === 'table'" class="table-figure"><figcaption v-if="b.title"><strong><RichText :text="b.title" /></strong></figcaption>
        <p v-if="b.head.length > 2" class="s-small mb-1 d-md-none d-print-none">Scroll sideways to see all {{ b.head.length }} columns.</p>
        <div class="table-scroll" tabindex="0" role="region" :aria-label="b.title || 'Table'"><table class="s-table" :class="{ many: b.head.length > 9 }"><thead v-if="b.head.length"><tr><th v-for="h in heads(b.head)" :key="h.at" :colspan="h.wide" :scope="h.wide > 1 ? 'colgroup' : 'col'"><RichText :text="h.text" /></th></tr></thead>
          <tbody><tr v-for="(r, k) in b.rows" :key="k"><th v-if="r.band" :colspan="b.head.length || 1" scope="colgroup" class="band"><span class="stay"><RichText :text="r.band" /></span></th><template v-else><td v-for="c in spans(r.cells)" :key="c.at" :colspan="c.wide"><RichText :text="c.text" /></td></template></tr></tbody></table></div>
        <p v-for="(t, k) in b.notes" :key="k" class="s-small s-muted mb-1"><RichText :text="t" /></p></figure>
    </template>
  </div>
</template>
<style scoped>
/* A sheet of paper cannot be scrolled: a table of many columns gets narrow margins and may break its words */
@media print { .many :is(th, td) { padding: .15rem; overflow-wrap: anywhere; } }
</style>
