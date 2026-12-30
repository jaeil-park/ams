<template>
  <!-- 정렬 가능한 표 머리글. 누를 때마다 오름차순, 내림차순이 번갈아 바뀐다. -->
  <th
    :class="['cursor-pointer select-none whitespace-nowrap hover:text-ink', active ? '!text-brand' : '']"
    :aria-sort="active ? (state.order === 'asc' ? 'ascending' : 'descending') : 'none'"
    @click="emit('sort', field)"
  >
    <span class="inline-flex items-center gap-1" :class="align === 'right' ? 'flex-row-reverse' : ''">
      <slot>{{ label }}</slot>
      <svg v-if="!active" class="h-3 w-3 shrink-0 opacity-50" fill="none" viewBox="0 0 24 24" stroke="currentColor">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 16V4m0 0L3 8m4-4l4 4m6 0v12m0 0l4-4m-4 4l-4-4" />
      </svg>
      <svg v-else-if="state.order === 'asc'" class="h-3 w-3 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 10l7-7m0 0l7 7m-7-7v18" />
      </svg>
      <svg v-else class="h-3 w-3 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 14l-7 7m0 0l-7-7m7 7V3" />
      </svg>
    </span>
  </th>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import type { SortState } from '@/utils/sort'

const props = withDefaults(defineProps<{
  field: string
  state: SortState
  label?: string
  align?: 'left' | 'right'
}>(), { label: '', align: 'left' })

const emit = defineEmits<{ (e: 'sort', field: string): void }>()
const active = computed(() => props.state.key === props.field)
</script>
