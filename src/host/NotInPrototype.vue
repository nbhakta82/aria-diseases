<script setup>
import { RouterLink } from 'vue-router'
import { DISEASES } from '../disease/index.js'
</script>

<template>
  <div class="container py-4">
    <div class="card p-4 text-center">
      <p class="display-5 text-primary mb-3" aria-hidden="true"><i class="fas fa-tools"></i></p>
      <h1>This page is not part of the prototype</h1>
      <p>Only the {{ DISEASES.length > 1 ? 'pages of the diseases below' : 'leukemia pages' }} were built here. Everything else is in the live ARIA Guide.</p>
      <p v-if="DISEASES.length > 1">What a guideline itself says on supportive care stands under Pre-evaluations of its disease, if it has such a chapter.</p>
      <div class="d-flex flex-wrap justify-content-center gap-2">
        <a class="btn btn-primary" href="https://aria.stjude.org" target="_blank" rel="noopener">
          Open the live ARIA Guide <i class="fas fa-external-link-alt ms-1" aria-hidden="true"></i>
          <span class="visually-hidden">(new tab)</span>
        </a>
        <RouterLink v-for="d in DISEASES" :key="d.code" class="btn btn-outline-primary" :to="`/${d.slug}/treatment-plan`">Go to {{ d.code === 'ALL' ? 'leukemia' : d.name }}</RouterLink>
        <RouterLink class="btn btn-outline-primary" to="/">Prototype home</RouterLink>
      </div>
    </div>
  </div>
</template>
