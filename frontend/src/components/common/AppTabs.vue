<template>
  <div class="flex items-center gap-1 border-b border-line select-none overflow-x-auto overflow-y-hidden">
    <button
      v-for="tab in tabs"
      :key="tab.value"
      type="button"
      :class="[
        'relative flex items-center gap-2 px-4 py-2.5 text-xs font-semibold whitespace-nowrap transition-colors border-b-2 -mb-px',
        modelValue === tab.value
          ? 'border-brand text-brand'
          : 'border-transparent text-ink-3 hover:text-ink hover:border-line-2'
      ]"
      @click="emit('update:modelValue', tab.value)"
    >
      <span
        v-if="tab.dotClass"
        class="h-1.5 w-1.5 rounded-full shrink-0"
        :class="tab.dotClass"
      ></span>
      <span>{{ tab.label }}</span>
      <span
        v-if="tab.count !== undefined"
        :class="[
          'px-1.5 py-0.5 rounded-full text-3xs font-bold leading-none tabular-nums',
          modelValue === tab.value ? 'bg-brand/15 text-brand' : 'bg-surface-3 text-ink-3'
        ]"
      >
        {{ tab.count }}
      </span>
    </button>
  </div>
</template>

<script setup lang="ts">
export interface TabDefinition {
  /** 탭 식별자 — 상위 화면이 필터 값으로 사용 */
  value: string
  label: string
  /** 우측 건수 배지 (미지정 시 배지 숨김) */
  count?: number
  /** 라벨 앞 상태 색상 점 (tailwind 배경 클래스) */
  dotClass?: string
}

defineProps<{
  modelValue: string
  tabs: TabDefinition[]
}>()

const emit = defineEmits<{
  (e: 'update:modelValue', value: string): void
}>()
</script>
