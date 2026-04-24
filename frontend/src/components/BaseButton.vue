<script setup lang="ts">
interface Props {
  variant?: 'primary' | 'secondary' | 'ghost' | 'danger' | 'success'
  size?: 'sm' | 'md' | 'lg'
  type?: 'button' | 'submit' | 'reset'
  disabled?: boolean
  loading?: boolean
  fullWidth?: boolean
}

withDefaults(defineProps<Props>(), {
  variant: 'primary',
  size: 'md',
  type: 'button',
  disabled: false,
  loading: false,
  fullWidth: false,
})

defineEmits<{
  click: [event: MouseEvent]
}>()
</script>

<template>
  <button
    :type="type"
    :class="[
      'base-button',
      `base-button--${variant}`,
      `base-button--${size}`,
      {
        'base-button--full-width': fullWidth,
        'base-button--loading': loading,
      },
    ]"
    :disabled="disabled || loading"
    @click="$emit('click', $event)"
  >
    <span v-if="loading" class="base-button__spinner" aria-hidden="true"></span>
    <span :class="{ 'base-button__content--hidden': loading }">
      <slot />
    </span>
  </button>
</template>

<style scoped>
.base-button {
  position: relative;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  min-height: 2.9rem;
  padding: 0 1.05rem;
  border: 1px solid transparent;
  border-radius: var(--radius-pill);
  font-weight: 700;
  letter-spacing: 0.02em;
  transition:
    transform var(--duration-fast) var(--ease-out),
    background var(--duration-normal) var(--ease-out),
    border-color var(--duration-normal) var(--ease-out),
    color var(--duration-normal) var(--ease-out),
    opacity var(--duration-fast) var(--ease-out);
}

.base-button:hover:not(:disabled) {
  transform: translateY(-1px);
}

.base-button:active:not(:disabled) {
  transform: translateY(0);
}

.base-button:disabled {
  opacity: 0.52;
}

.base-button--primary {
  background:
    linear-gradient(135deg, color-mix(in oklab, var(--brand-gold) 84%, white), color-mix(in oklab, var(--brand-copper) 76%, black));
  color: var(--text-inverse);
  box-shadow: var(--shadow-button);
}

.base-button--primary:hover:not(:disabled) {
  filter: brightness(1.03);
}

.base-button--secondary {
  border-color: var(--border-default);
  background: color-mix(in oklab, var(--bg-elevated) 88%, black);
  color: var(--text-primary);
}

.base-button--secondary:hover:not(:disabled) {
  border-color: var(--border-strong);
  background: color-mix(in oklab, var(--brand-gold) 8%, var(--bg-elevated));
}

.base-button--ghost {
  color: var(--text-secondary);
  background: transparent;
}

.base-button--ghost:hover:not(:disabled) {
  color: var(--brand-gold);
  background: color-mix(in oklab, var(--brand-gold) 8%, transparent);
}

.base-button--danger {
  border-color: color-mix(in oklab, var(--danger) 26%, transparent);
  background: color-mix(in oklab, var(--danger) 18%, var(--bg-panel));
  color: color-mix(in oklab, var(--danger) 82%, white);
}

.base-button--danger:hover:not(:disabled) {
  background: color-mix(in oklab, var(--danger) 26%, var(--bg-panel));
}

.base-button--success {
  border-color: color-mix(in oklab, var(--success) 34%, transparent);
  background: color-mix(in oklab, var(--success) 18%, var(--bg-panel));
  color: color-mix(in oklab, var(--success) 84%, white);
}

.base-button--success:hover:not(:disabled) {
  background: color-mix(in oklab, var(--success) 26%, var(--bg-panel));
}

.base-button--success:disabled {
  opacity: 1;
  border-color: color-mix(in oklab, var(--success) 42%, transparent);
  background: color-mix(in oklab, var(--success) 20%, var(--bg-panel));
  color: color-mix(in oklab, var(--success) 88%, white);
}

.base-button--sm {
  min-height: 2.4rem;
  padding: 0 0.8rem;
  font-size: var(--text-sm);
}

.base-button--md {
  font-size: var(--text-md);
}

.base-button--lg {
  min-height: 3.25rem;
  padding: 0 1.35rem;
  font-size: var(--text-lg);
}

.base-button--full-width {
  width: 100%;
}

.base-button__spinner {
  position: absolute;
  width: 1rem;
  height: 1rem;
  border: 2px solid currentColor;
  border-right-color: transparent;
  border-radius: 50%;
  animation: spin 0.7s linear infinite;
}

.base-button__content--hidden {
  visibility: hidden;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}
</style>
