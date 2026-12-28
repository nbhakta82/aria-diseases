<script setup>
import { RouterLink } from 'vue-router'
import { DISEASES } from '../disease/index.js'
import { FORMS } from './forms.js'
import { moreGroups } from './several.js'

const all = '/acute-lymphoblastic-leukemia'
const choices = [
  { to: `${all}/treatment-plan`, icon: 'fa-prescription-bottle-alt', title: 'Treatment', text: 'Choose hospital resources and backbone, follow the decision tree, and open a plan.' },
  { to: `${all}/treatment-plan/ALL-C-COG-B2/2`, icon: 'fa-syringe', title: 'Example of a course', text: 'Consolidation of plan ALL-C-COG-B2, with doses for a height, weight and age.' },
  { to: `${all}/pre-evaluations`, icon: 'fa-stethoscope', title: 'Pre-evaluations', text: 'Recommended tests, differential diagnosis and pathology.' },
  { to: `${all}/staging-risk`, icon: 'fa-exclamation-triangle', title: 'Staging/Risk', text: 'CNS status and the risk tables of both backbones.' },
  { to: '/review', icon: 'fa-check-double', title: 'Questions for experts', text: 'Points where the guideline and the course list differ. They wait for an answer.' },
  { to: '/team', icon: 'fa-users', title: 'Who is working', text: 'The people building and checking this section.' }
]
// With a second disease the page has one group of cards for each
const more = moreGroups(DISEASES, FORMS)
const groups = more.length ? [{ title: 'Leukemia', choices }, ...more] : [{ title: '', choices }]
</script>

<template>
  <div class="container py-4">
    <h1>{{ more.length ? 'Disease pages' : 'Acute lymphoblastic leukemia' }} in the ARIA Guide: a prototype</h1>
    <p class="lead">
      This site shows {{ more.length ? 'the guidelines of each disease below in the place they would have' : 'the leukemia guideline (version 1.4) in the place it would have' }} in the ARIA Guide, so that
      clinicians can try it and say what should change. The menus and page frame are a stand-in, not the real ARIA Guide.
      <strong>Do not use it to care for patients.</strong>
    </p>
    <section v-for="group in groups" :key="group.title">
    <h2 v-if="group.title" class="home-group">{{ group.title }}</h2>
    <ul class="home-choices">
      <li v-for="choice in group.choices" :key="choice.to" class="card">
        <span class="home-choices__icon" aria-hidden="true"><i class="fas" :class="choice.icon"></i></span>
        <component :is="group.title ? 'h3' : 'h2'" class="home-title">
          <RouterLink class="stretched-link" :to="choice.to">{{ choice.title }}</RouterLink>
        </component>
        <p>{{ choice.text }}</p>
      </li>
    </ul>
    </section>
  </div>
</template>

<style scoped>
.home-choices {
  display: flex;
  flex-wrap: wrap;
  gap: 1.25rem;
  margin: 1.5rem 0 0;
  padding: 0;
  list-style: none;
}
.home-choices .card {
  position: relative;
  flex: 1 1 20rem;
  padding: 1.5rem;
  text-align: center;
  border: 2px solid #e3d5e9;
}
.home-choices .card:hover {
  background: #f8f4fa;
  border-color: #712d91;
}
.home-choices .card:focus-within {
  outline: 3px solid #712d91;
  outline-offset: 2px;
}
.home-choices__icon {
  margin-bottom: 0.75rem;
  color: #712d91;
  font-size: 2rem;
}
.home-group {
  margin-top: 2rem;
}
.home-title {
  font-size: 1.2rem;
  font-weight: 600;
}
.home-choices a {
  color: #491367;
  text-decoration: none;
}
.home-choices a:focus-visible {
  outline: none;
}
.home-choices p {
  margin: 0;
}
</style>
