<script setup>
// Stand-in for the ARIA disease page: title, five-step bar and breadcrumb around the slot.
import { computed, ref } from 'vue'
import { RouterLink } from 'vue-router'
import WindowBox from '../disease/components/WindowBox.vue'

const props = defineProps({
  diseaseName: { type: String, required: true },
  slug: { type: String, required: true },
  updated: { type: String, default: '' },
  activeStep: { type: String, default: 'treatment' }
})
const about = ref(false)

const steps = computed(() => [
  { id: 'pre-evaluations', label: 'Pre-evaluations', icon: 'fa-stethoscope', to: `/${props.slug}/pre-evaluations` },
  { id: 'staging-risk', label: 'Staging/Risk', icon: 'fa-exclamation-triangle', to: `/${props.slug}/staging-risk` },
  { id: 'treatment', label: 'Treatment', icon: 'fa-prescription-bottle-alt', to: `/${props.slug}/treatment-plan` },
  { id: 'supportive-care', label: 'Supportive Care', icon: 'fa-hand-holding-heart', to: null },
  { id: 'survivorship', label: 'Survivorship', icon: 'fa-envira', brand: true, to: null }
])
// ARIA shows surgery and radiotherapy without the five steps, and names them in the title
const alone = computed(() => ['surgery', 'radiotherapy'].includes(props.activeStep))
const current = computed(() => steps.value.find((s) => s.id === props.activeStep) || { label: props.activeStep.replace(/^./, (c) => c.toUpperCase()) })
</script>

<template>
  <div class="container disease-frame">
    <div class="disease-frame__title" :class="{ 'disease-frame__title--alone': alone }">
      <h1>{{ diseaseName }}<template v-if="alone">: {{ current.label }}</template></h1>
      <span v-if="!alone" class="badge disease-frame__badge">Beta</span>
      <button v-if="!alone" type="button" class="disease-frame__info d-print-none" aria-haspopup="dialog" aria-label="About this page" @click="about = true"><i class="fas fa-info-circle" aria-hidden="true"></i></button>
    </div>
    <div v-if="about" class="ag-dis"><WindowBox title="About this page" size="lg" @close="about = false"><p class="mb-0">Beta.<template v-if="updated"> Guideline of {{ updated }}.</template> This page is a prototype for testing and is not for clinical use. Its content has not completed expert review.</p></WindowBox></div>

    <nav v-if="!alone" class="disease-steps d-print-none" aria-label="Disease pathway">
      <ol>
        <li v-for="step in steps" :key="step.id" :class="{ active: step.id === activeStep }">
          <RouterLink
            v-if="step.to"
            :to="step.to"
            active-class=""
            exact-active-class=""
            :aria-current="step.id === activeStep ? 'step' : undefined"
          >
            <i class="fas" :class="step.icon" aria-hidden="true"></i> <span class="disease-steps__label">{{ step.label }}</span>
          </RouterLink>
          <span v-else class="disease-steps__disabled">
            <i :class="[step.brand ? 'fab' : 'fas', step.icon]" aria-hidden="true"></i> <span class="disease-steps__label">{{ step.label }}</span>
            <span class="visually-hidden">(not in this prototype)</span>
          </span>
        </li>
      </ol>
    </nav>

    <nav class="ag-breadcrumb d-print-none" aria-label="Breadcrumb">
      <ol>
        <li><RouterLink to="/">Home</RouterLink></li>
        <li>
          <RouterLink :to="`/${slug}/treatment-plan`" exact-active-class="" :aria-current="undefined">{{
            diseaseName
          }}</RouterLink>
        </li>
        <li v-if="current" aria-current="page">{{ current.label }}</li>
      </ol>
    </nav>

    <slot />
  </div>
</template>

<style scoped>
.disease-frame {
  padding-top: 2rem;
}
.disease-frame__title {
  display: flex;
  align-items: flex-start;
  gap: 0.25rem 2px;
  margin-bottom: 1.75rem;
}
/* ARIA leaves more room under the title on the pages without the five steps */
.disease-frame__title--alone {
  margin-bottom: 2.75rem;
}
.disease-frame__title h1 {
  margin: 0;
  font-size: calc(1.325rem + 0.9vw);
}
/* ARIA's label for a new disease */
.disease-frame__badge {
  background: #712d91;
  margin-top: 0.5rem;
  padding-block: 0.25rem;
  font-size: 1rem;
  white-space: normal;
}
.disease-frame__info {
  padding: 0 0.25rem;
  border: 0;
  background: none;
  color: #6c757d;
  line-height: 1;
}
@media (pointer: coarse) {
  .disease-frame__info {
    min-width: 44px;
    min-height: 44px;
  }
}
.disease-steps ol {
  display: flex;
  gap: 1px;
  margin: 0;
  padding: 0;
  overflow: hidden;
  border-radius: 0.25rem;
  background: #e3d5e9;
  box-shadow: var(--ag-shadow);
  list-style: none;
}
.disease-steps li {
  position: relative;
  display: flex;
  flex: 1 1 0;
  min-width: 0;
  background: #fff;
}
.disease-steps a,
.disease-steps__disabled {
  display: flex;
  flex: 1;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  min-height: 56px;
  padding: 1rem 0.5rem;
  color: #712d91;
  font-weight: 600;
  text-align: center;
  text-decoration: none;
}
.disease-steps a:hover {
  text-decoration: underline;
}
.disease-steps a:focus-visible {
  outline-offset: -3px;
}
.disease-steps__disabled {
  color: #6c757d;
  cursor: default;
}
.disease-steps li.active {
  background: #e3d5e9;
}
.disease-steps li.active a {
  color: #712d91;
}

/* Chevrons pointing into and out of the active step, when the bar is one row */
@media (min-width: 992px) {
  .disease-steps li.active:not(:first-child)::before,
  .disease-steps li.active:not(:last-child)::after {
    content: '';
    position: absolute;
    top: 50%;
    height: 30px;
    margin-top: -15px;
    z-index: 1;
    width: 16px;
    pointer-events: none;
  }
  .disease-steps li.active::before {
    left: 0;
    background: #fff;
    clip-path: polygon(0 0, 100% 50%, 0 100%);
  }
  .disease-steps li.active::after {
    left: 100%;
    background: #e3d5e9;
    clip-path: polygon(0 0, 100% 50%, 0 100%);
  }
  .disease-steps ol {
    overflow: visible;
  }
}
/* On a phone only the signs, as in ARIA; the words stay for screen readers */
@media (max-width: 575.98px) {
  .disease-steps__label {
    position: absolute;
    width: 1px;
    height: 1px;
    overflow: hidden;
    clip-path: inset(50%);
  }
}
@media (min-width: 1200px) {
  .disease-frame__title h1 {
    font-size: 2rem;
  }
}
.disease-steps li {
  padding: 0;
  line-height: 1.5;
}
</style>
