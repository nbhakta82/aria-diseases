import { createApp } from 'vue'
import { createPinia } from 'pinia'
import { createRouter, createWebHashHistory } from 'vue-router'
import 'bootstrap/dist/css/bootstrap.min.css'
import 'bootstrap/dist/js/bootstrap.bundle.min.js'
import '@fortawesome/fontawesome-free/css/all.min.css'
import './aria-theme.css'
import { createDiseasePages } from '../disease/index.js'
import App from './App.vue'
import HomeView from './HomeView.vue'
import NotInPrototype from './NotInPrototype.vue'

const repo = { owner: 'nbhakta82', name: 'aria-diseases' }
const ARIA = 'https://aria.stjude.org'
const pages = createDiseasePages({
  // ARIA has no address for a single topic or library file yet, so these open the page they stand on
  links: {
    care: () => `${ARIA}/care-book/supportive-care`,
    library: () => `${ARIA}/library`,
    tool: (code) => (code === 'ALLCNS' ? `${ARIA}/care-tools/acute-leukemia-cns` : null),
    survivorship: (slug) => `https://nbhakta82.github.io/aria-survivorship/#/${slug}/survivorship`
  },
  review: (number, code) => `#/review${code === 'ALL' ? '' : `/${code}`}?q=${number}`
})

const router = createRouter({
  history: createWebHashHistory(),
  routes: [
    { path: '/', name: 'host-home', component: HomeView },
    ...pages.routes,
    { path: '/team', name: 'host-team', component: () => import('./TeamView.vue'), meta: { title: 'Who is working' } },
    { path: '/review/:code?', name: 'host-review', component: () => import('./ReviewPage.vue'), meta: { title: 'Questions for clinical experts' } },
    { path: '/:pathMatch(.*)*', name: 'host-missing', component: NotInPrototype }
  ],
  scrollBehavior: (to, from, saved) => saved || (to.path.split('/')[2] !== from.path.split('/')[2] ? { top: 0 } : false)
})
router.afterEach((to) => { document.title = `${to.meta.title ? `${to.params.id ? `${to.params.id} | ` : ''}${to.meta.title} | ` : ''}ARIA Guide prototype` })

// After a new version is published, an open page still asks for the old files: load it again, once
window.addEventListener('vite:preloadError', (event) => {
  if (Date.now() - Number(sessionStorage.getItem('reloaded') || 0) < 20000) return
  sessionStorage.setItem('reloaded', String(Date.now()))
  event.preventDefault()
  window.location.reload()
})

createApp(App, { repo }).use(createPinia()).use(router).use(pages).mount('#app')
