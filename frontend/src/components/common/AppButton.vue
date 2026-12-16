<template>
  <button
    :type="type"
    :disabled="disabled || loading"
    :class="[
      'inline-flex items-center justify-center px-4 py-2 text-sm font-semibold rounded-lg transition-all focus:outline-none focus-visible:ring-2 focus-visible:ring-brand/50 disabled:opacity-50 disabled:cursor-not-allowed',
      variantClasses,
      customClass
    ]"
  >
    <svg v-if="loading" class="animate-spin -ml-1 mr-2 h-4 w-4 text-current" fill="none" viewBox="0 0 24 24">
      <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
      <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
    </svg>
    <slot />
  </button>
</template>

<script setup lang="ts">
import { computed } from 'vue'

interface Props {
  type?: 'button' | 'submit' | 'reset'
  variant?: 'primary' | 'secondary' | 'ghost' | 'danger'
  loading?: boolean
  disabled?: boolean
  class?: string
}

const props = withDefaults(defineProps<Props>(), {
  type: 'button',
  variant: 'primary',
  loading: false,
  disabled: false,
  class: ''
})

const customClass = computed(() => props.class)

const variantClasses = computed(() => {
  switch (props.variant) {
    case 'primary':
      return 'btn-accent border border-transparent'
    case 'secondary':
      return 'bg-surface-2 hover:bg-hover text-ink-2 border border-line-2'
    case 'ghost':
      return 'bg-transparent hover:bg-hover text-ink-3 border border-transparent'
    case 'danger':
      return 'bg-rose-600 hover:bg-rose-500 text-white border border-transparent shadow-[0_4px_14px_-6px_rgb(225_29_72/.7)]'
    default:
      return 'btn-accent'
  }
})
</script>
