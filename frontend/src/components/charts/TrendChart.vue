<template>
  <div ref="wrap" class="relative w-full" :style="{ height: `${height}px` }" @mouseleave="hover = -1">
    <svg :width="w" :height="height" class="block">
      <defs>
        <linearGradient v-for="s in series" :id="`${uid}-${s.key}`" :key="s.key" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" :stop-color="s.color" stop-opacity=".38" />
          <stop offset="1" :stop-color="s.color" stop-opacity="0" />
        </linearGradient>
      </defs>
      <!-- 가로 눈금 -->
      <g>
        <line v-for="t in ticks" :key="t" :x1="padL" :x2="w - padR" :y1="y(t)" :y2="y(t)" stroke="rgb(var(--c-line))" stroke-dasharray="3 4" />
        <text v-for="t in ticks" :key="`l${t}`" :x="padL - 8" :y="y(t) + 4" text-anchor="end" class="num" font-size="10.5" fill="rgb(var(--c-ink-4))">{{ t }}</text>
      </g>
      <!-- 시리즈 -->
      <g v-for="s in lineSeries" :key="s.key">
        <path :d="area(s.key)" :fill="`url(#${uid}-${s.key})`" />
        <path :d="line(s.key)" fill="none" :stroke="s.color" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round" />
      </g>
      <!-- 점 시리즈 (예: 프로젝트 완료) -->
      <g v-for="s in dotSeries" :key="s.key">
        <template v-for="(d, i) in data" :key="i">
          <circle v-if="d[s.key] > 0" :cx="x(i)" :cy="y(d[lineSeries[0]?.key ?? s.key])" :r="3.5 + Math.min(d[s.key], 4)" :fill="s.color" fill-opacity=".9" stroke="rgb(var(--c-surface))" stroke-width="2" />
        </template>
      </g>
      <!-- x 라벨 -->
      <text v-for="(d, i) in data" :key="`x${i}`" :x="x(i)" :y="height - 6" text-anchor="middle" class="num" font-size="10.5" fill="rgb(var(--c-ink-4))">{{ d[labelKey] }}</text>
      <!-- 호버 -->
      <line v-if="hover >= 0" :x1="x(hover)" :x2="x(hover)" :y1="padT" :y2="height - padB" stroke="rgb(var(--c-accent))" stroke-opacity=".5" />
      <rect
        v-for="(d, i) in data" :key="`h${i}`"
        :x="x(i) - colW / 2" :y="0" :width="colW" :height="height" fill="transparent"
        @mouseenter="hover = i"
      />
    </svg>
    <div
      v-if="hover >= 0"
      class="pointer-events-none absolute top-1 rounded-lg border border-brand/40 bg-surface/95 px-3 py-2 text-[11.5px] shadow-xl backdrop-blur"
      :style="{ left: `${Math.min(Math.max(x(hover) - 70, 0), w - 150)}px` }"
    >
      <div class="font-bold text-ink mb-1">{{ data[hover]?.[labelKey] }}{{ labelSuffix }}</div>
      <div v-for="s in series" :key="s.key" class="flex items-center gap-2 text-ink-3">
        <i class="inline-block h-2 w-2 rounded-sm" :style="{ background: s.color }"></i>{{ s.label }}
        <b class="ml-auto pl-4 num text-ink">{{ data[hover]?.[s.key] }}</b>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

export interface TrendSeries { key: string; label: string; color: string; type?: 'line' | 'dot' }

const props = withDefaults(defineProps<{
  data: Record<string, any>[]
  series: TrendSeries[]
  labelKey?: string
  labelSuffix?: string
  height?: number
}>(), { labelKey: 'label', labelSuffix: '', height: 240 })

const uid = `tc-${Math.random().toString(36).slice(2, 9)}`
const wrap = ref<HTMLElement | null>(null)
const w = ref(600)
const hover = ref(-1)
const padL = 34, padR = 12, padT = 14, padB = 26
let ro: ResizeObserver | null = null
onMounted(() => {
  ro = new ResizeObserver(() => { if (wrap.value) w.value = wrap.value.clientWidth })
  if (wrap.value) { ro.observe(wrap.value); w.value = wrap.value.clientWidth }
})
onBeforeUnmount(() => ro?.disconnect())

const lineSeries = computed(() => props.series.filter(s => s.type !== 'dot'))
const dotSeries = computed(() => props.series.filter(s => s.type === 'dot'))
const max = computed(() => {
  const m = Math.max(1, ...props.data.flatMap(d => lineSeries.value.map(s => Number(d[s.key]) || 0)))
  const mag = Math.pow(10, Math.floor(Math.log10(m)))
  return Math.ceil(m / mag) * mag
})
const ticks = computed(() => [0, 1, 2, 3, 4].map(i => Math.round((max.value / 4) * i)))
const colW = computed(() => (w.value - padL - padR) / Math.max(props.data.length - 1, 1))
const x = (i: number) => padL + i * colW.value
const y = (v: number) => padT + (1 - (Number(v) || 0) / max.value) * (props.height - padT - padB)

function smooth(key: string) {
  const pts = props.data.map((d, i): [number, number] => [x(i), y(d[key])])
  const first = pts[0]
  if (!first) return ''
  let d = `M${first[0]},${first[1]}`
  for (let i = 1; i < pts.length; i++) {
    const [x0, y0] = pts[i - 1]!; const [x1, y1] = pts[i]!
    const cx = (x0 + x1) / 2
    d += ` C${cx},${y0} ${cx},${y1} ${x1},${y1}`
  }
  return d
}
const line = (key: string) => smooth(key)
const area = (key: string) => {
  const d = smooth(key)
  if (!d) return ''
  return `${d} L${x(props.data.length - 1)},${props.height - padB} L${x(0)},${props.height - padB}Z`
}
</script>
