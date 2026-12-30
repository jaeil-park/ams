<template>
  <svg :width="size" :height="size" :viewBox="`0 0 ${size} ${size}`">
    <g :transform="`translate(${size / 2},${size / 2}) rotate(-90)`" fill="none" :stroke-width="thickness">
      <circle :r="r" stroke="rgb(var(--c-line))" />
      <circle
        v-for="s in arcs" :key="s.label" :r="r" :stroke="s.color"
        :stroke-dasharray="`${s.len} ${circ}`" :stroke-dashoffset="-s.offset"
        stroke-linecap="butt" class="transition-all duration-700"
      >
        <title>{{ s.label }} {{ s.value }}</title>
      </circle>
    </g>
    <text :x="size / 2" :y="size / 2 + 2" text-anchor="middle" font-size="32" font-weight="800" fill="rgb(var(--c-ink))" class="num">{{ center }}</text>
    <text :x="size / 2" :y="size / 2 + 25" text-anchor="middle" font-size="13.5" fill="rgb(var(--c-ink-4))">{{ caption }}</text>
  </svg>
</template>

<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(defineProps<{
  segments: { label: string; value: number; color: string }[]
  center?: string
  caption?: string
  size?: number
  thickness?: number
}>(), { center: '', caption: '', size: 200, thickness: 16 })

const r = computed(() => props.size / 2 - props.thickness / 2 - 4)
const circ = computed(() => 2 * Math.PI * r.value)
const arcs = computed(() => {
  const total = props.segments.reduce((a, s) => a + s.value, 0) || 1
  let off = 0
  const gap = props.segments.filter(s => s.value > 0).length > 1 ? 2 : 0
  return props.segments.filter(s => s.value > 0).map(s => {
    const len = Math.max((s.value / total) * circ.value - gap, 0.5)
    const arc = { ...s, len, offset: off }
    off += len + gap
    return arc
  })
})
</script>
