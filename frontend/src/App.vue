<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import AuthLayout from '@/layouts/AuthLayout.vue'
import MainLayout from '@/layouts/MainLayout.vue'

const route = useRoute()

const layoutComponent = computed(() => route.meta.layout === 'auth' ? AuthLayout : MainLayout)
</script>

<template>
  <component :is="layoutComponent">
    <router-view />
  </component>
</template>

<style lang="scss">
#app {
  min-height: 100vh;
  isolation: isolate;
}

.surface-panel {
  position: relative;
  border: 1px solid var(--border-default);
  border-radius: var(--radius-lg);
  background:
    linear-gradient(180deg, color-mix(in oklab, var(--bg-panel-strong) 88%, black), color-mix(in oklab, var(--bg-panel) 92%, black));
  box-shadow: var(--shadow-panel);
}

.surface-panel::before {
  content: '';
  position: absolute;
  inset: 1px;
  border-radius: calc(var(--radius-lg) - 1px);
  background:
    linear-gradient(180deg, color-mix(in oklab, var(--brand-gold) 4%, transparent), transparent 28%);
  pointer-events: none;
}

.section-eyebrow {
  display: inline-flex;
  align-items: center;
  gap: var(--space-2);
  color: var(--brand-gold);
  font-size: var(--text-xs);
  letter-spacing: 0.18em;
  text-transform: uppercase;
}

.section-eyebrow::before {
  content: '';
  width: 2.4rem;
  height: 1px;
  background: color-mix(in oklab, var(--brand-gold) 50%, transparent);
}

.capsule {
  display: inline-flex;
  align-items: center;
  gap: var(--space-2);
  min-height: 2rem;
  padding: 0.35rem 0.8rem;
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-pill);
  background: color-mix(in oklab, var(--bg-canvas) 68%, black);
  color: var(--text-secondary);
  font-size: var(--text-sm);
}

.status-success {
  color: color-mix(in oklab, var(--success) 76%, white);
  background: var(--success-surface);
}

.status-warning {
  color: color-mix(in oklab, var(--warning) 72%, white);
  background: var(--warning-surface);
}

.status-danger {
  color: color-mix(in oklab, var(--danger) 76%, white);
  background: var(--danger-surface);
}

.feedback-banner {
  padding: var(--space-3) var(--space-4);
  border: 1px solid transparent;
  border-radius: var(--radius-md);
  font-size: var(--text-sm);
}

.feedback-banner.error {
  border-color: color-mix(in oklab, var(--danger) 24%, transparent);
  background: var(--danger-surface);
  color: color-mix(in oklab, var(--danger) 78%, white);
}

.feedback-banner.success {
  border-color: color-mix(in oklab, var(--success) 24%, transparent);
  background: var(--success-surface);
  color: color-mix(in oklab, var(--success) 78%, white);
}

.feedback-banner.info {
  border-color: color-mix(in oklab, var(--brand-gold) 18%, transparent);
  background: color-mix(in oklab, var(--brand-gold) 10%, transparent);
  color: var(--text-secondary);
}

.grain-overlay {
  position: relative;
}

.grain-overlay::after {
  content: '';
  position: absolute;
  inset: 0;
  border-radius: inherit;
  background-image:
    linear-gradient(0deg, transparent 0%, oklch(1 0 0 / 0.02) 100%),
    radial-gradient(circle at 20% 20%, oklch(1 0 0 / 0.04) 0 1px, transparent 1px);
  background-size: auto, 6px 6px;
  mix-blend-mode: soft-light;
  opacity: 0.35;
  pointer-events: none;
}

.page-shell {
  display: flex;
  flex-direction: column;
  gap: var(--space-5);
}

.page-title {
  font-family: var(--font-display);
  font-size: clamp(2rem, 4vw, 3.2rem);
  line-height: 1.04;
}

.page-subtitle {
  max-width: 62ch;
  color: var(--text-secondary);
  font-size: var(--text-md);
}

@media (max-width: 720px) {
  .surface-panel {
    border-radius: var(--radius-md);
  }
}
</style>
