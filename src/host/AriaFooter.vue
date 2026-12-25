<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'

const props = defineProps({
  repo: { type: Object, required: true }
})

const route = useRoute()
const year = new Date().getFullYear()
const partners = ['St. Jude Global', 'SIOP', 'Childhood Cancer International', 'PROS', 'IPSO']
const links = [
  { label: 'About ARIA Guide', href: 'https://aria.stjude.org/about' },
  { label: 'FAQ', href: 'https://aria.stjude.org/faq' },
  { label: 'Terms of Use and Medical Disclaimer', href: 'https://aria.stjude.org/terms-of-use' },
  { label: 'Nondiscrimination Notice', href: 'https://global.stjude.org/en-us/nondiscrimination-notice.html' },
  { label: 'St. Jude Global', href: 'https://global.stjude.org' },
  { label: 'stjude.org', href: 'https://www.stjude.org' },
  { label: 'together.stjude.org', href: 'https://together.stjude.org' },
  { label: 'Contacts and Support', href: 'https://aria.stjude.org/contact' }
]

const feedbackUrl = computed(() => {
  // The view within the page, never anything typed: measurements are not in the address
  const view = ['section', 'tab', 'details', 'stratum', 'backbone', 'ageGroup'].filter((k) => /^[\w-]{1,20}$/.test(route.query[k] || '')).map((k) => `${k}=${route.query[k]}`).join('&')
  const page = view ? `${route.path}?${view}` : route.path
  const query = new URLSearchParams({
    title: `Feedback on ${route.path}`,
    body: `Page: ${page}\n\nDo not include any patient information.\n\n`
  })
  return `https://github.com/${props.repo.owner}/${props.repo.name}/issues/new?${query}`
})
</script>

<template>
  <footer class="ag-footer d-print-none">
    <a v-if="route.name !== 'host-review'" class="ag-feedback" :href="feedbackUrl" target="_blank" rel="noopener"><i class="fas fa-question-circle" aria-hidden="true"></i> Feedback<span class="visually-hidden"> on this page (opens GitHub in a new tab)</span></a>
    <div class="container">
      <p>The ongoing ARIA global initiative is only made possible through close partnerships with these organizations:</p>
      <ul class="ag-footer__partners">
        <li v-for="partner in partners" :key="partner">{{ partner }}</li>
      </ul>
    </div>
    <div class="ag-footer__bottom"><div class="container">
      <p class="ag-footer__disclaimer">
        This is a prototype for testing, built as a stand-in for the ARIA Guide. It is not for clinical use. Content has
        not completed expert review and is not to replace or direct medical judgment. Users must independently verify all
        content and outputs.
      </p>
      <ul class="ag-footer__links">
        <li v-for="link in links" :key="link.label">
          <a :href="link.href" target="_blank" rel="noopener">{{ link.label }}</a>
        </li>
      </ul>
      <p class="ag-footer__copyright">
        &copy; Copyright {{ year }}. St. Jude Children's Research Hospital, a not-for-profit, section 501(c)(3).
      </p>
    </div></div>
  </footer>
</template>

<style scoped>
.ag-footer {
  clear: both;
  margin-top: 3rem;
  padding: 1.5rem 0 0;
  background: #fff;
  color: #495057;
  font-size: .9rem;
  text-align: center;
}
.ag-footer ul {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  margin: 0 0 1.25rem;
  padding: 0;
  list-style: none;
}
.ag-footer__partners {
  gap: 0.5rem 2.5rem;
  color: #491367;
  font-size: 1rem;
  font-weight: 600;
}
.ag-footer__links {
  gap: 0.25rem 1.5rem;
}
.ag-footer__links a {
  color: #712d91;
  font-weight: 600;
}
.ag-footer__disclaimer {
  max-width: 60rem;
  margin-inline: auto;
}
.ag-footer__copyright {
  margin: 0;
}
.ag-footer__bottom {
  margin-top: 1rem;
  padding: 1rem 1rem 4.5rem;
  background: #491367;
  color: #fff;
}
@media (min-width: 1200px) {
  .ag-footer__bottom {
    padding-bottom: 1rem;
  }
}
/* As in ARIA, on every page; below 1200px the room under the last line keeps it off */
.ag-feedback {
  position: fixed;
  right: 1.25rem;
  bottom: 1.25rem;
  z-index: 1000;
  padding: 0.6rem 1.25rem;
  border-radius: 1.5rem;
  background: #491367;
  box-shadow: 0 .2rem .4rem #00000040;
  color: #fff;
  font-weight: 600;
  text-decoration: none;
}
.ag-feedback:hover {
  color: #fff;
  text-decoration: underline;
}
@media (max-width: 991.98px) {
  /* On a phone or tablet it would lie over buttons: there it stands at the top of the footer */
  .ag-feedback {
    position: static;
    display: inline-block;
    margin-bottom: 1rem;
  }
}
.ag-footer__bottom .ag-footer__disclaimer,
.ag-footer__bottom .ag-footer__copyright,
.ag-footer__bottom a {
  color: #fff;
}
.ag-footer__links a {
  font-size: 1rem;
  font-weight: 400;
  text-decoration: underline;
}
</style>
