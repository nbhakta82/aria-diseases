import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// The module alone, for the ARIA application to import. ARIA supplies these libraries.
const external = ['vue', 'vue-router', 'pinia', 'bootstrap']

export default defineConfig({
  plugins: [vue()],
  publicDir: false,
  build: {
    outDir: 'dist-lib',
    cssCodeSplit: false,
    lib: {
      entry: 'src/disease/index.js',
      formats: ['es'],
      fileName: 'disease-pages',
      cssFileName: 'disease-pages'
    },
    rollupOptions: {
      external: (id) => external.some((name) => id === name || id.startsWith(`${name}/`))
    }
  }
})
