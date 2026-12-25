<script setup>
import RichText from './RichText.vue'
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
        <div class="table-scroll" tabindex="0" role="region" :aria-label="b.title || 'Table'"><table class="s-table"><thead v-if="b.head.length"><tr><th v-for="(h, k) in b.head" :key="k" scope="col"><RichText :text="h" /></th></tr></thead>
          <tbody><tr v-for="(r, k) in b.rows" :key="k"><th v-if="r.band" :colspan="b.head.length || 1" scope="colgroup" class="band"><RichText :text="r.band" /></th><template v-else><td v-for="(c, j) in r.cells" :key="j"><RichText :text="c" /></td></template></tr></tbody></table></div>
        <p v-for="(t, k) in b.notes" :key="k" class="s-small s-muted mb-1"><RichText :text="t" /></p></figure>
    </template>
  </div>
</template>
