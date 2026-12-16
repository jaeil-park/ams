<template>
  <svg :width="width" :height="height" :viewBox="`0 0 ${width} ${height}`" class="overflow-visible">
    <defs>
      <linearGradient :id="gid" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" :stop-color="color" stop-opacity=".35" />
        <stop offset="1" :stop-color="color" stop-opacity="0" />
      </linearGradient>
    </defs>
    <path v-if="area" :d="areaPath" :fill="`url(#${gid})`" />
    <polyline :points="points" fill="none" :stroke="color" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" />
  </svg>
</template>

<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(defineProps<{
  values: number[]
  color?: string
  width?: number
  height?: number
  area?: boolean
}>(), { color: '#22d3ee', width: 96, height: 34, area: true })

const gid = `sp-${Math.random().toString(36).slice(2, 9)}`

const coords = computed(() => {
  const v = props.values.length > 1 ? props.values : [0, ...(props.values.length ? props.values : [0])]
  const max = Math.max(...v, 1)
  const min = Math.min(...v, 0)
  const span = max - min || 1
  const step = props.width / (v.length - 1)
  return v.map((n, i): [number, number] => [i * step, props.height - 2 - ((n - min) / span) * (props.height - 4)])
})
const points = computed(() => coords.value.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(' '))
const areaPath = computed(() => {
  const c = coords.value
  if (!c.length) return ''
  return `M${c.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(' L')} L${props.width},${props.height} L0,${props.height}Z`
})
</script>
