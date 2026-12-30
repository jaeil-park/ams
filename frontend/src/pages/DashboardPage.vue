<template>
  <div class="space-y-4">
    <!-- Title -->
    <div class="flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 class="page-title">운영 현황</h1>
        <p class="page-desc">
          서버·파트·프로젝트·워런티를 한 화면에서 감시합니다 · 60초마다 자동 새로고침
          <span v-if="updatedAt" class="num ml-1">(마지막 {{ updatedAt }})</span>
        </p>
      </div>
      <div class="flex items-center gap-2">
        <div class="flex rounded-lg border border-line bg-surface p-[3px]">
          <button
            v-for="y in yearChoices" :key="y" type="button"
            :class="[
              'rounded-md px-3 py-1 text-xs font-semibold transition-colors num',
              year === y ? 'bg-surface-3 text-ink ring-1 ring-inset ring-line-2' : 'text-ink-3 hover:text-ink'
            ]"
            @click="setYear(y)"
          >{{ y }}년</button>
        </div>
        <button
          type="button"
          class="h-8 w-8 grid place-items-center rounded-lg border border-line bg-surface text-ink-3 hover:text-ink"
          title="지금 새로고침"
          @click="refreshAll"
        >
          <svg :class="['h-4 w-4', loading ? 'animate-spin' : '']" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" /></svg>
        </button>
        <AppButton class="text-xs py-1.5" @click="goTo('projects', { create: '1' })">+ 프로젝트 등록</AppButton>
      </div>
    </div>

    <!-- KPI -->
    <div class="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-3">
      <button
        v-for="k in kpiTiles" :key="k.key" type="button"
        class="panel kpi-tile group relative overflow-hidden p-4 text-left transition-transform hover:-translate-y-0.5"
        :style="{ '--kc': k.color }"
        @click="k.onClick && k.onClick()"
      >
        <div class="text-[14px] font-medium text-ink-3">{{ k.label }}</div>
        <div class="mt-1.5 flex items-baseline gap-1">
          <span class="num text-[36px] font-extrabold leading-none tracking-tight" :class="k.alert ? 'text-rose-400' : 'text-ink'">{{ fmt(k.value) }}</span>
          <span class="text-xs text-ink-4">{{ k.unit }}</span>
        </div>
        <div class="mt-2 text-[13.5px] font-medium" :class="k.subClass || 'text-ink-4'">{{ k.sub }}</div>
        <Sparkline v-if="k.spark" class="absolute right-3 top-3.5 opacity-90 hidden 2xl:block" :width="68" :height="24" :values="k.spark" :color="k.color" />
      </button>
    </div>

    <!-- Row 2: 추이 · 서버 상태 · 워런티 -->
    <div class="grid grid-cols-1 xl:grid-cols-2 min-[1680px]:grid-cols-[minmax(0,2.1fr)_minmax(0,1fr)_minmax(0,1fr)] gap-3">
      <div class="panel p-4 xl:col-span-2 min-[1680px]:col-span-1">
        <div class="panel-title">
          월별 납품 추이 <span class="panel-sub">{{ year }}년 · 납품일정 기준</span>
          <div class="ml-auto flex gap-3 text-[13.5px] font-medium text-ink-3">
            <span v-for="s in trendSeries" :key="s.key" class="flex items-center gap-1.5">
              <i class="inline-block h-2 w-2" :class="s.type === 'dot' ? 'rounded-full' : 'rounded-sm'" :style="{ background: s.color }"></i>{{ s.label }}
            </span>
          </div>
        </div>
        <TrendChart class="mt-3" :data="trendData" :series="trendSeries" label-key="label" label-suffix="" :height="315" />
      </div>

      <div class="panel p-4 flex flex-col">
        <div class="panel-title">서버 상태 분포 <span class="ml-auto num text-[13.5px] text-ink-4">{{ fmt(serverTotal) }}대</span></div>
        <div class="flex-1 grid place-items-center py-2">
          <DonutChart :segments="serverSegments" :center="`${deliveredRate}%`" caption="납품 완료율" />
        </div>
        <div class="grid grid-cols-2 gap-x-4 gap-y-1.5 text-[14px]">
          <button
            v-for="s in serverSegments" :key="s.key" type="button"
            class="flex items-center gap-2 text-ink-3 hover:text-ink text-left"
            @click="goTo('inventory', { status: s.key })"
          >
            <i class="inline-block h-2 w-2 rounded-sm" :style="{ background: s.color }"></i>{{ s.label }}
            <b class="ml-auto num text-ink">{{ fmt(s.value) }}</b>
          </button>
        </div>
      </div>

      <div class="panel p-4">
        <div class="panel-title">워런티 만료 임박 <span class="ml-auto text-[13.5px] font-medium text-ink-4">90일 이내</span></div>
        <div v-if="!overview?.warranty.items.length" class="py-10 text-center text-xs text-ink-4">
          90일 안에 만료되는 서버가 없습니다.
        </div>
        <ul v-else class="mt-3 space-y-2.5">
          <li
            v-for="w in overview.warranty.items.slice(0, 6)" :key="w.server_id"
            class="grid grid-cols-[46px_1fr_auto] items-center gap-2.5 cursor-pointer rounded-md -mx-1.5 px-1.5 py-0.5 hover:bg-hover"
            @click="goTo('inventory', { search: w.serial_tag })"
          >
            <span class="num text-[13.5px] text-ink-4">D-{{ w.days_left }}</span>
            <div class="min-w-0">
              <div class="truncate text-[15px] text-ink"><span class="num">{{ w.serial_tag }}</span> · {{ w.model }}</div>
              <div class="truncate text-[13.5px] text-ink-4">{{ w.customer || '미할당' }}{{ w.project ? ` · ${w.project}` : '' }}</div>
            </div>
            <span :class="['sev', sevClass(w.days_left)]">{{ sevLabel(w.days_left) }}</span>
          </li>
        </ul>
      </div>
    </div>

    <!-- Row 3: 고객사 · 파트 · 승인 -->
    <div class="grid grid-cols-1 xl:grid-cols-2 min-[1680px]:grid-cols-[minmax(0,1.25fr)_minmax(0,1fr)_minmax(0,1fr)] gap-3">
      <div class="panel p-4 xl:col-span-2 min-[1680px]:col-span-1">
        <div class="panel-title">
          고객사별 납품 현황 <span class="panel-sub">서버 기준</span>
          <div class="ml-auto flex gap-3 text-[13.5px] font-medium text-ink-3">
            <span v-for="s in STATUS_META" :key="s.key" class="flex items-center gap-1.5"><i class="inline-block h-2 w-2 rounded-sm" :style="{ background: s.color }"></i>{{ s.short }}</span>
          </div>
        </div>
        <div v-if="!customerRows.length" class="py-10 text-center text-xs text-ink-4">데이터가 없습니다.</div>
        <div v-else class="mt-3 space-y-2.5">
          <div v-for="c in customerRows.slice(0, 7)" :key="c.customer" class="grid grid-cols-[136px_1fr_54px] items-center gap-3 text-[15px]">
            <span class="truncate text-ink-2" :title="c.customer">{{ c.customer }}</span>
            <div class="flex h-2.5 overflow-hidden rounded-full bg-surface-3">
              <span
                v-for="s in STATUS_META" :key="s.key"
                :style="{ width: `${(100 * (c.statuses[s.key] || 0)) / customerMax}%`, background: s.color }"
                :title="`${s.label} ${c.statuses[s.key] || 0}`"
              ></span>
            </div>
            <b class="num text-right text-ink">{{ fmt(c.total) }}</b>
          </div>
        </div>
      </div>

      <div class="panel p-4">
        <div class="panel-title">파트 보유 현황 <span class="panel-sub">카테고리별 · 클릭하면 목록</span></div>
        <div v-if="!parts.length" class="py-10 text-center text-xs text-ink-4">등록된 파트가 없습니다.</div>
        <div v-else class="mt-3 grid grid-cols-4 gap-2">
          <button
            v-for="p in parts.slice(0, 8)" :key="p.category" type="button"
            class="rounded-lg border p-2.5 text-left transition-colors hover:border-brand/50"
            :class="p.qty <= LOW_STOCK ? 'border-rose-500/35 bg-rose-500/10' : 'border-line'"
            :style="p.qty > LOW_STOCK ? { background: `rgb(var(--c-accent) / ${0.04 + 0.12 * (p.qty / partsMax)})` } : {}"
            @click="goTo('parts', { search: p.category })"
          >
            <span class="block truncate text-[13.5px] text-ink-3">{{ p.category }}</span>
            <b class="num block text-[20px] font-extrabold" :class="p.qty <= LOW_STOCK ? 'text-rose-400' : 'text-ink'">{{ fmt(p.qty) }}</b>
            <em class="not-italic text-[13px] text-ink-4">{{ p.qty <= LOW_STOCK ? '부족' : `${p.item_count}종` }}</em>
          </button>
        </div>
      </div>

      <div v-if="authStore.isAdmin" class="panel p-4">
        <div class="panel-title">
          승인 대기
          <button type="button" class="ml-auto text-[13.5px] font-medium text-ink-4 hover:text-brand" @click="goTo('approvals')">
            {{ approvalsTotal }}건 · 전체 보기 →
          </button>
        </div>
        <div v-if="!approvals.length" class="py-10 text-center text-xs text-ink-4">처리할 승인 요청이 없습니다.</div>
        <ul v-else class="mt-2 divide-y divide-line">
          <li v-for="a in approvals" :key="a.id" class="flex items-center gap-3 py-2.5">
            <div :class="['h-8 w-8 shrink-0 grid place-items-center rounded-lg text-sm font-bold', a.resource_type === 'PART_USAGE' ? 'bg-teal-500/15 text-teal-400' : 'bg-violet-500/15 text-violet-400']">
              {{ a.resource_type === 'PART_USAGE' ? '↗' : '±' }}
            </div>
            <div class="min-w-0 flex-1">
              <div class="truncate text-[15px] font-semibold text-ink">{{ approvalTitle(a) }}</div>
              <div class="truncate text-[13.5px] text-ink-4">{{ a.reason || '-' }} · {{ ago(a.created_at) }}</div>
            </div>
            <button type="button" class="rounded-md border border-emerald-500/35 bg-emerald-500/15 px-2.5 py-1 text-[13.5px] font-semibold text-emerald-500 dark:text-emerald-300" @click="goTo('approvals')">처리</button>
          </li>
        </ul>
      </div>
      <div v-else class="panel p-4">
        <div class="panel-title">진행중 프로젝트 <span class="ml-auto num text-[13.5px] text-ink-4">{{ overview?.in_progress.length || 0 }}건</span></div>
        <ProjectProgressList :items="overview?.in_progress || []" @open="openProject" />
      </div>
    </div>

    <!-- Row 4: 이벤트 · 진행중 -->
    <div class="grid grid-cols-1 xl:grid-cols-[1.6fr_1fr] gap-3">
      <div class="panel p-4">
        <div class="panel-title">최근 작업 기록 <span class="panel-sub">등록·수정·삭제·발송</span>
          <button v-if="authStore.isAdmin" type="button" class="ml-auto text-[13.5px] font-medium text-ink-4 hover:text-brand" @click="goTo('audit-logs')">감사 로그 →</button>
        </div>
        <table class="mt-2 w-full text-[15px]">
          <thead>
            <tr class="border-b border-line text-left text-[13.5px] text-ink-4">
              <th class="py-2 pr-3 font-semibold w-[128px]">시각</th>
              <th class="py-2 pr-3 font-semibold w-[92px]">구분</th>
              <th class="py-2 pr-3 font-semibold">내용</th>
              <th class="py-2 font-semibold w-[104px]">담당</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="!overview?.events.length"><td colspan="4" class="py-8 text-center text-ink-4">기록이 없습니다.</td></tr>
            <tr v-for="e in overview?.events || []" :key="e.id" class="border-b border-line/60 last:border-0">
              <td class="py-2 pr-3 num text-ink-3 whitespace-nowrap">{{ shortTime(e.at) }}</td>
              <td class="py-2 pr-3"><span :class="['sev', actionClass(e.action)]">{{ actionLabel(e.action) }}</span></td>
              <td class="py-2 pr-3 text-ink truncate max-w-0 w-full">{{ resourceLabel(e.resource_type) }} {{ e.summary ? `· ${e.summary}` : `#${e.resource_id ?? ''}` }}</td>
              <td class="py-2 text-ink-3 whitespace-nowrap">{{ e.user }}</td>
            </tr>
          </tbody>
        </table>
      </div>

      <div class="panel p-4">
        <div class="panel-title">진행중 프로젝트
          <button type="button" class="ml-auto text-[13.5px] font-medium text-ink-4 hover:text-brand" @click="goTo('projects', { status: 'IN_PROGRESS', year: '' })">
            {{ overview?.in_progress.length || 0 }}건 · 전체 →
          </button>
        </div>
        <ProjectProgressList :items="overview?.in_progress || []" @open="openProject" />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, defineComponent, h, onMounted, onUnmounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import api from '@/utils/api'
import { useAuthStore } from '@/stores/auth'
import AppButton from '@/components/common/AppButton.vue'
import Sparkline from '@/components/charts/Sparkline.vue'
import TrendChart from '@/components/charts/TrendChart.vue'
import type { TrendSeries } from '@/components/charts/TrendChart.vue'
import DonutChart from '@/components/charts/DonutChart.vue'

const router = useRouter()
const authStore = useAuthStore()

const LOW_STOCK = 3
const STATUS_META = [
  { key: 'DELIVERED', label: '납품완료', short: '납품', color: '#3b82f6' },
  { key: 'IN_STOCK', label: '재고', short: '재고', color: '#22c55e' },
  { key: 'RESERVED', label: '예약', short: '예약', color: '#f59e0b' },
  { key: 'SCHEDULED', label: '납품예정', short: '예정', color: '#a78bfa' },
  { key: 'RMA', label: 'RMA', short: 'RMA', color: '#ef4444' },
]

// ─── 상태 ───────────────────────────────────────────────
const thisYear = new Date().getFullYear()
const yearChoices = [thisYear - 1, thisYear]
const year = ref(thisYear)
const loading = ref(false)
const updatedAt = ref('')
const kpi = ref<any>({})
const overview = ref<any>(null)
const customerDeliveries = ref<any[]>([])
const parts = ref<any[]>([])
const approvals = ref<any[]>([])
const approvalsTotal = ref(0)
let timer: ReturnType<typeof setInterval> | null = null

async function load<T>(url: string, params?: any): Promise<T | null> {
  try {
    const res = await api.get(url, { params })
    return res.data as T
  } catch (error) {
    console.error(`${url} 조회 실패:`, error)
    return null
  }
}

async function refreshAll() {
  loading.value = true
  const [k, o, c, p, a] = await Promise.all([
    load<any>('/dashboard/kpi'),
    load<any>('/dashboard/overview', { year: year.value }),
    load<any>('/dashboard/customer-delivery'),
    load<any>('/dashboard/parts-summary'),
    authStore.isAdmin ? load<any>('/approvals', { status: 'PENDING', page: 1, limit: 4 }) : Promise.resolve(null),
  ])
  if (k) kpi.value = k.data
  if (o) overview.value = o.data
  if (c) customerDeliveries.value = c.data
  if (p) parts.value = p.data
  if (a) { approvals.value = a.data; approvalsTotal.value = a.meta?.total || a.data.length }
  const d = new Date()
  updatedAt.value = `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}:${String(d.getSeconds()).padStart(2, '0')}`
  loading.value = false
}

function setYear(y: number) {
  year.value = y
  refreshAll()
}

onMounted(() => {
  refreshAll()
  timer = setInterval(refreshAll, 60000)
})
onUnmounted(() => { if (timer) clearInterval(timer) })

// ─── 파생 값 ────────────────────────────────────────────
const monthly = computed<any[]>(() => overview.value?.monthly || [])
const serverStatus = computed<Record<string, number>>(() => overview.value?.server_status || {})
const serverTotal = computed(() => Object.values(serverStatus.value).reduce((a, b) => a + b, 0))
const serverSegments = computed(() => STATUS_META.map(s => ({ ...s, value: serverStatus.value[s.key] || 0 })))
const deliveredRate = computed(() => serverTotal.value ? Math.round((100 * (serverStatus.value.DELIVERED || 0)) / serverTotal.value) : 0)

const trendSeries: TrendSeries[] = [
  { key: 'servers', label: '납품 서버', color: '#22d3ee' },
  { key: 'parts_out', label: '파트 출고', color: '#a78bfa' },
  { key: 'projects_completed', label: '프로젝트 완료', color: '#f59e0b', type: 'dot' },
]
const trendData = computed(() => monthly.value.map(m => ({ ...m, label: `${String(m.month).padStart(2, '0')}월` })))

const customerRows = computed(() => customerDeliveries.value
  .map(c => ({ ...c, total: Object.values(c.statuses as Record<string, number>).reduce((a, b) => a + b, 0) }))
  .sort((a, b) => b.total - a.total))
const customerMax = computed(() => Math.max(1, ...customerRows.value.map(c => c.total)))
const partsMax = computed(() => Math.max(1, ...parts.value.map(p => p.qty)))

const kpiTiles = computed(() => {
  const o = overview.value
  const thisMonth = new Date().getMonth()
  const serversThisMonth = year.value === thisYear ? (monthly.value[thisMonth]?.servers || 0) : 0
  const doneThisMonth = year.value === thisYear ? (monthly.value[thisMonth]?.projects_completed || 0) : 0
  const partsOutThisMonth = year.value === thisYear ? (monthly.value[thisMonth]?.parts_out || 0) : 0
  return [
    { key: 'stock', label: '재고 서버', value: kpi.value.in_stock_servers ?? 0, unit: '대', color: '#22c55e',
      sub: `이번 달 납품 ${serversThisMonth}대`, spark: monthly.value.map(m => m.servers),
      onClick: () => goTo('inventory', { status: 'IN_STOCK' }) },
    { key: 'waiting', label: '대기 프로젝트', value: kpi.value.waiting_projects ?? 0, unit: '건', color: '#fb923c',
      sub: '전체 연도 기준', onClick: () => goTo('projects', { status: 'WAITING', year: '' }) },
    { key: 'progress', label: '진행중', value: kpi.value.in_progress_projects ?? 0, unit: '건', color: '#22d3ee',
      sub: delayedCount.value ? `일정 지난 건 ${delayedCount.value}건` : '일정 지연 없음',
      subClass: delayedCount.value ? 'text-rose-400' : 'text-ink-4',
      onClick: () => goTo('projects', { status: 'IN_PROGRESS', year: '' }) },
    { key: 'done', label: `완료 (${year.value}년)`, value: o?.completed_year ?? 0, unit: '건', color: '#3b82f6',
      sub: year.value === thisYear ? `이번 달 ${doneThisMonth}건` : `${year.value}년 합계`,
      subClass: doneThisMonth ? 'text-emerald-500' : 'text-ink-4',
      spark: cumulative(monthly.value.map(m => m.projects_completed)),
      onClick: () => goTo('projects', { status: 'COMPLETED', year: String(year.value) }) },
    { key: 'parts', label: '파트 보유', value: o?.parts_total ?? 0, unit: '개', color: '#a78bfa',
      sub: `이번 달 출고 ${partsOutThisMonth}개`, spark: monthly.value.map(m => m.parts_out),
      onClick: () => goTo('parts') },
    { key: 'warranty', label: '워런티 90일 내 만료', value: o?.warranty.d90 ?? 0, unit: '대', color: '#ef4444',
      alert: (o?.warranty.d30 ?? 0) > 0, sub: `30일 이내 ${o?.warranty.d30 ?? 0}대`,
      subClass: (o?.warranty.d30 ?? 0) > 0 ? 'text-rose-400' : 'text-ink-4',
      onClick: () => goTo('warranty') },
  ] as any[]
})

const delayedCount = computed(() => (overview.value?.in_progress || []).filter((p: any) => p.days_left !== null && p.days_left < 0).length)

function cumulative(v: number[]) {
  let acc = 0
  return v.map(n => (acc += n))
}

// ─── 표시 도우미 ────────────────────────────────────────
const fmt = (n: number) => (n ?? 0).toLocaleString('ko-KR')

function sevClass(days: number) {
  if (days <= 30) return 'sev-hi'
  if (days <= 60) return 'sev-av'
  return 'sev-in'
}
function sevLabel(days: number) {
  if (days <= 30) return '긴급'
  if (days <= 60) return '주의'
  return '예정'
}

const ACTIONS: Record<string, [string, string]> = {
  CREATE: ['등록', 'sev-in'], UPDATE: ['수정', 'sev-ok'], DELETE: ['삭제', 'sev-hi'], SEND: ['발송', 'sev-av'],
  APPROVE: ['승인', 'sev-ok'], REJECT: ['반려', 'sev-hi'],
}
const actionLabel = (a: string) => ACTIONS[a]?.[0] || a
const actionClass = (a: string) => ACTIONS[a]?.[1] || 'sev-in'

const RESOURCES: Record<string, string> = {
  SERVER: '서버', PART: '파트', PROJECT: '프로젝트', CUSTOMER: '고객사', CONTACT: '담당자', ADDRESS: '납품주소',
  WARRANTY: '워런티', USER: '사용자', APPROVAL: '승인', PART_USAGE: '파트 출고', PART_REPORT: '재고 보고 메일',
  ATTACHMENT: '첨부파일',
}
const resourceLabel = (r: string) => RESOURCES[r] || r

function shortTime(iso: string | null) {
  if (!iso) return '-'
  const d = new Date(iso)
  const p = (n: number) => String(n).padStart(2, '0')
  return `${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`
}

function ago(iso: string) {
  const s = (Date.now() - new Date(iso).getTime()) / 1000
  if (s < 3600) return `${Math.max(1, Math.round(s / 60))}분 전`
  if (s < 86400) return `${Math.round(s / 3600)}시간 전`
  return `${Math.round(s / 86400)}일 전`
}

function approvalTitle(a: any) {
  const kind = a.resource_type === 'PART_USAGE' ? '파트 출고' : a.resource_type === 'PART_QTY' ? '재고 수량 변경' : a.resource_type
  const qty = a.payload?.qty ?? a.payload?.target_qty
  return `${kind} · ${a.resource_label || `#${a.resource_id}`}${qty !== undefined ? ` ×${qty}` : ''}`
}

function goTo(name: string, query: Record<string, string> = {}) {
  router.push({ name, query })
}

function openProject(p: any) {
  router.push({ name: 'projects', query: { search: p.po_number } })
}

// ─── 진행중 프로젝트 목록 (두 곳에서 재사용) ─────────────
const ProjectProgressList = defineComponent({
  props: { items: { type: Array as () => any[], required: true } },
  emits: ['open'],
  setup(props, { emit }) {
    return () => {
      if (!props.items.length) {
        return h('div', { class: 'py-10 text-center text-xs text-ink-4' }, '진행중인 프로젝트가 없습니다.')
      }
      return h('ul', { class: 'mt-3 space-y-3.5' }, props.items.slice(0, 5).map((p: any) => {
        const pct = p.checklist_total ? Math.round((100 * p.checklist_done) / p.checklist_total) : 0
        const late = p.days_left !== null && p.days_left < 0
        const dday = p.days_left === null ? '일정 미정' : late ? `+${-p.days_left}일 지연` : `D-${p.days_left}`
        return h('li', { class: 'cursor-pointer group', onClick: () => emit('open', p) }, [
          h('div', { class: 'flex items-center justify-between gap-3 text-[15px]' }, [
            h('span', { class: 'truncate text-ink group-hover:text-brand' }, p.name),
            h('span', { class: ['num shrink-0 text-[13.5px]', late ? 'text-rose-400' : 'text-ink-4'] }, dday),
          ]),
          h('div', { class: 'mt-1.5 h-1.5 overflow-hidden rounded-full bg-surface-3' }, [
            h('span', {
              class: 'block h-full rounded-full',
              style: { width: `${Math.max(pct, 4)}%`, background: late ? 'linear-gradient(90deg,#f59e0b,#ef4444)' : 'linear-gradient(90deg,#22d3ee,#3b82f6)' },
            }),
          ]),
          h('div', { class: 'mt-1.5 flex gap-1.5 text-[13px] text-ink-3' }, [
            h('span', { class: 'rounded-full border border-line-2 px-2 py-px' }, p.customer),
            h('span', { class: 'rounded-full border border-line-2 px-2 py-px num' }, `체크리스트 ${p.checklist_done}/${p.checklist_total}`),
          ]),
        ])
      }))
    }
  },
})
</script>

<style scoped>
.kpi-tile::after {
  content: "";
  position: absolute;
  inset: 0 0 auto 0;
  height: 2px;
  background: var(--kc);
  box-shadow: 0 0 14px var(--kc);
  opacity: .9;
}
</style>
