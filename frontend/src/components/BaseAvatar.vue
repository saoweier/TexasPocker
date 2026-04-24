<script setup lang="ts">
import { computed } from 'vue'

interface Props {
  src?: string | null
  alt?: string
  name?: string
  size?: 'xs' | 'sm' | 'md' | 'lg' | 'xl'
  shape?: 'circle' | 'square' | 'rounded'
  status?: 'online' | 'offline' | 'away' | 'busy'
}

const props = withDefaults(defineProps<Props>(), {
  src: null,
  alt: '',
  name: '',
  size: 'md',
  shape: 'circle',
  status: undefined,
})

const initials = computed(() => {
  if (!props.name) return '?'
  return props.name.trim().slice(0, 1).toUpperCase()
})

const bgStyle = computed(() => {
  if (!props.name) {
    return {
      background: 'linear-gradient(145deg, color-mix(in oklab, var(--brand-copper) 58%, white), color-mix(in oklab, var(--brand-wine) 64%, black))',
    }
  }

  let hash = 0
  for (let index = 0; index < props.name.length; index += 1) {
    hash = props.name.charCodeAt(index) + ((hash << 5) - hash)
  }

  const hue = 15 + Math.abs(hash % 40)
  return {
    background: `linear-gradient(145deg, oklch(0.62 0.09 ${hue}), oklch(0.38 0.09 ${hue - 8}))`,
  }
})
</script>

<template>
  <span :class="['base-avatar', `base-avatar--${size}`, `base-avatar--${shape}`]">
    <img v-if="src" :src="src" :alt="alt || name" class="base-avatar__image" />
    <span v-else class="base-avatar__fallback" :style="bgStyle">
      {{ initials }}
    </span>

    <span v-if="status" :class="['base-avatar__status', `base-avatar__status--${status}`]"></span>
  </span>
</template>

<style scoped>
.base-avatar {
  position: relative;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  flex-shrink: 0;
  border: 1px solid color-mix(in oklab, var(--brand-gold) 18%, transparent);
  background: color-mix(in oklab, var(--bg-elevated) 86%, black);
  color: var(--brand-cream);
  box-shadow: inset 0 1px 0 oklch(1 0 0 / 0.06);
}

.base-avatar--xs {
  width: 1.75rem;
  height: 1.75rem;
  font-size: 0.65rem;
}

.base-avatar--sm {
  width: 2.2rem;
  height: 2.2rem;
  font-size: 0.8rem;
}

.base-avatar--md {
  width: 2.9rem;
  height: 2.9rem;
  font-size: 0.95rem;
}

.base-avatar--lg {
  width: 4rem;
  height: 4rem;
  font-size: 1.2rem;
}

.base-avatar--xl {
  width: 5.4rem;
  height: 5.4rem;
  font-size: 1.7rem;
}

.base-avatar--circle {
  border-radius: 50%;
}

.base-avatar--square {
  border-radius: var(--radius-sm);
}

.base-avatar--rounded {
  border-radius: var(--radius-md);
}

.base-avatar__image,
.base-avatar__fallback {
  width: 100%;
  height: 100%;
}

.base-avatar__image {
  object-fit: cover;
}

.base-avatar__fallback {
  display: grid;
  place-items: center;
  font-family: var(--font-display);
  font-weight: 700;
}

.base-avatar__status {
  position: absolute;
  right: 0;
  bottom: 0;
  width: 0.78rem;
  height: 0.78rem;
  border: 2px solid var(--bg-canvas);
  border-radius: 50%;
}

.base-avatar__status--online {
  background: var(--success);
}

.base-avatar__status--offline {
  background: var(--text-soft);
}

.base-avatar__status--away {
  background: var(--warning);
}

.base-avatar__status--busy {
  background: var(--danger);
}
</style>
