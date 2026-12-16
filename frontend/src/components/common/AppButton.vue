<template>
  <button
    :type="type"
    :disabled="disabled || loading"
    :class="[
      'inline-flex items-center justify-center font-semibold rounded-lg transition-all focus:outline-none focus-visible:ring-2 focus-visible:ring-brand/50 disabled:opacity-50 disabled:cursor-not-allowed',
      variantClasses,
      sizeDefaults,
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
  variant?: 'primary' | 'secondary' | 'ghost' | 'danger' | 'danger-soft'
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

// class 로 넘긴 여백·글자 크기가 기본값과 섞여 무시되지 않도록, 지정한 항목은 기본값을 빼고 붙인다
const sizeDefaults = computed(() => {
  const c = ` ${props.class} `
  return [
    /\s(px|p)-/.test(c) ? '' : 'px-4',
    /\s(py|p)-/.test(c) ? '' : 'py-2',
    /\stext-(\d?xs|sm|base|lg|xl|\[)/.test(c) ? '' : 'text-sm',
  ].join(' ')
})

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
    case 'danger-soft':
      return 'bg-rose-500/10 hover:bg-rose-500/20 text-rose-600 dark:text-rose-300 border border-rose-500/30'
    default:
      return 'btn-accent'
  }
})
</script>
