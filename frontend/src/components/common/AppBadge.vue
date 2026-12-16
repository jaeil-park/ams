<template>
  <span :class="['inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full text-xs font-semibold ring-1 ring-inset whitespace-nowrap', badgeClasses]">
    <span :class="['h-1.5 w-1.5 rounded-full shrink-0', dotClasses]"></span>
    <slot>{{ label || statusLabel }}</slot>
  </span>
</template>

<script setup lang="ts">
import { computed } from 'vue'

type StatusType =
  | 'IN_STOCK'
  | 'RESERVED'
  | 'SCHEDULED'
  | 'IN_PROGRESS'
  | 'DELIVERED'
  | 'WAITING'
  | 'RMA'
  | 'COMPLETED'
  | 'ACTIVE'
  | 'INACTIVE'
  | 'PENDING'
  | 'APPROVED'
  | 'REJECTED'
  | string

interface Props {
  status?: StatusType
  label?: string
}

const props = defineProps<Props>()

const STATUS_LABELS: Record<string, string> = {
  IN_STOCK: '재고',
  RESERVED: '예약',
  SCHEDULED: '납품예정',
  IN_PROGRESS: '진행중',
  DELIVERED: '납품완료',
  WAITING: '대기',
  RMA: 'RMA',
  COMPLETED: '완료',
  ACTIVE: '활성',
  INACTIVE: '비활성',
  PENDING: '대기중',
  APPROVED: '승인됨',
  REJECTED: '반려됨',
}

const statusLabel = computed(() => STATUS_LABELS[props.status ?? ''] ?? props.status ?? '-')

const badgeClasses = computed(() => {
  switch (props.status) {
    case 'IN_STOCK':
    case 'ACTIVE':
    case 'COMPLETED':
    case 'APPROVED':
      return 'bg-emerald-500/10 text-emerald-700 ring-emerald-500/25 dark:text-emerald-300'
    case 'RESERVED':
    case 'PENDING':
      return 'bg-amber-500/10 text-amber-700 ring-amber-500/25 dark:text-amber-300'
    case 'SCHEDULED':
      return 'bg-blue-500/10 text-blue-700 ring-blue-500/25 dark:text-blue-300'
    case 'IN_PROGRESS':
      return 'bg-cyan-500/10 text-cyan-700 ring-cyan-500/25 dark:text-cyan-300'
    case 'DELIVERED':
      return 'bg-blue-500/10 text-blue-700 ring-blue-500/25 dark:text-blue-300'
    case 'WAITING':
      return 'bg-orange-500/10 text-orange-700 ring-orange-500/25 dark:text-orange-300'
    case 'RMA':
    case 'REJECTED':
      return 'bg-rose-500/10 text-rose-700 ring-rose-500/25 dark:text-rose-300'
    case 'INACTIVE':
      return 'bg-slate-500/10 text-ink-2 ring-slate-500/25'
    default:
      return 'bg-slate-500/10 text-ink-2 ring-slate-500/25'
  }
})

const dotClasses = computed(() => {
  switch (props.status) {
    case 'IN_STOCK':
    case 'ACTIVE':
    case 'COMPLETED':
    case 'APPROVED':
      return 'bg-emerald-500 shadow-[0_0_6px_rgb(16_185_129)]'
    case 'RESERVED':
    case 'PENDING':
      return 'bg-amber-500'
    case 'SCHEDULED':
      return 'bg-blue-500'
    case 'IN_PROGRESS':
      return 'bg-cyan-500 shadow-[0_0_6px_rgb(6_182_212)]'
    case 'DELIVERED':
      return 'bg-blue-500'
    case 'WAITING':
      return 'bg-orange-500'
    case 'RMA':
    case 'REJECTED':
      return 'bg-rose-500 shadow-[0_0_6px_rgb(244_63_94)]'
    case 'INACTIVE':
      return 'bg-slate-400'
    default:
      return 'bg-slate-400'
  }
})
</script>
