<template>
  <div class="p-6 space-y-6">
    <!-- 페이지 헤더 -->
    <div>
      <h1 class="text-2xl font-bold text-slate-900">감사 로그</h1>
      <p class="text-sm text-slate-500 mt-1">모든 자산 변경 이력을 추적합니다 (ADMIN 전용)</p>
    </div>

    <!-- 필터 바 -->
    <div class="bg-white border border-slate-200 rounded-xl p-4 flex flex-wrap gap-3 items-center shadow-sm">
      <select
        v-model="filters.resource_type"
        class="border border-slate-300 rounded-lg px-3 py-2 text-sm font-medium text-slate-700 focus:outline-none focus:ring-2 focus:ring-blue-500"
      >
        <option value="">전체 자원</option>
        <option value="CUSTOMER">고객사</option>
        <option value="SERVER">서버</option>
        <option value="SERVER_BULK">서버(일괄)</option>
        <option value="PROJECT">프로젝트</option>
        <option value="PART">파트</option>
        <option value="PROJECT_ATTACHMENT">첨부 문서</option>
        <option value="WARRANTY">워런티</option>
        <option value="WARRANTY_LOOKUP">워런티 조회 기록</option>
        <option value="PART_REPORT">파트 재고 보고</option>
        <option value="USER">사용자</option>
      </select>

      <select
        v-model="filters.action"
        class="border border-slate-300 rounded-lg px-3 py-2 text-sm font-medium text-slate-700 focus:outline-none focus:ring-2 focus:ring-blue-500"
      >
        <option value="">전체 작업</option>
        <option value="CREATE">등록</option>
        <option value="UPDATE">수정</option>
        <option value="DELETE">삭제</option>
        <option value="SEND">메일 발송</option>
      </select>

      <div class="flex items-center gap-2">
        <span class="text-sm text-slate-500 font-medium">기간:</span>
        <input
          v-model="filters.date_from"
          type="date"
          class="border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
        <span class="text-slate-400">~</span>
        <input
          v-model="filters.date_to"
          type="date"
          class="border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
      </div>

      <button
        type="button"
        class="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm font-bold hover:bg-blue-700 transition-colors"
        @click="fetchLogs"
      >
        조회
      </button>
      <button
        type="button"
        class="px-3 py-2 text-slate-500 border border-slate-300 rounded-lg text-sm font-medium hover:bg-slate-50 transition-colors"
        @click="resetFilters"
      >
        초기화
      </button>

      <div class="ml-auto flex items-center gap-3">
        <span class="text-sm text-slate-400 whitespace-nowrap">총 {{ total }}건</span>
        <button
          type="button"
          class="px-3 py-2 text-slate-500 border border-slate-300 rounded-lg text-sm font-medium hover:bg-slate-50 transition-colors disabled:opacity-50"
          :disabled="!logs.length"
          @click="toggleAll"
        >
          {{ allOpen ? '모두 접기' : '모두 펼치기' }}
        </button>
      </div>
    </div>

    <!-- 감사 로그 테이블 -->
    <div class="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
      <div class="overflow-x-auto">
        <table class="min-w-full text-sm">
          <thead class="bg-slate-50 border-b border-slate-200">
            <tr>
              <th class="w-10"></th>
              <SortTh field="created_at" :state="sort" class="px-3 py-3 text-left font-bold text-slate-500" @sort="onSort">일시</SortTh>
              <SortTh field="action" :state="sort" class="px-3 py-3 text-left font-bold text-slate-500" @sort="onSort">작업</SortTh>
              <SortTh field="resource_type" :state="sort" class="px-3 py-3 text-left font-bold text-slate-500" @sort="onSort">구분</SortTh>
              <th class="px-3 py-3 text-left font-bold text-slate-500 whitespace-nowrap">대상</th>
              <th class="px-3 py-3 text-left font-bold text-slate-500 whitespace-nowrap">내용</th>
              <th class="px-3 py-3 text-left font-bold text-slate-500 whitespace-nowrap">작업자</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-100">
            <tr v-if="loading">
              <td colspan="7" class="px-4 py-10 text-center text-slate-400">
                <div class="flex justify-center">
                  <svg class="animate-spin h-5 w-5 text-blue-500" fill="none" viewBox="0 0 24 24">
                    <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"/>
                    <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"/>
                  </svg>
                </div>
              </td>
            </tr>
            <tr v-else-if="!logs.length">
              <td colspan="7" class="px-4 py-10 text-center text-slate-400 font-medium">
                조건에 해당하는 감사 로그가 없습니다.
              </td>
            </tr>
            <template v-for="{ log, rows, summary } in views" v-else :key="log.id">
              <tr
                class="cursor-pointer hover:bg-slate-50 transition-colors"
                :class="opened.has(log.id) ? 'bg-slate-50' : ''"
                @click="toggle(log.id)"
              >
                <td class="pl-4 py-2.5">
                  <button
                    type="button"
                    class="block text-slate-400 focus:outline-none focus-visible:ring-1 focus-visible:ring-blue-500 rounded"
                    :aria-expanded="opened.has(log.id)"
                    aria-label="상세 내역"
                    @click.stop="toggle(log.id)"
                  >
                    <ChevronRight class="w-4 h-4 transition-transform" :class="opened.has(log.id) ? 'rotate-90' : ''" />
                  </button>
                </td>
                <td class="px-3 py-2.5 text-slate-500 whitespace-nowrap tabular-nums">{{ formatDate(log.created_at) }}</td>
                <td class="px-3 py-2.5">
                  <span class="inline-block whitespace-nowrap px-2.5 py-0.5 rounded-full font-bold text-xs" :class="actionBadge(log.action)">
                    {{ actionLabel(log.action) }}
                  </span>
                </td>
                <td class="px-3 py-2.5 text-slate-500 whitespace-nowrap">{{ TYPE_LABEL[log.resource_type] || log.resource_type }}</td>
                <td class="px-3 py-2.5 w-[34%] min-w-[11rem] max-w-0 truncate font-semibold text-slate-700" :title="log.resource_label || ''">
                  {{ log.resource_label || (log.resource_id ? `#${log.resource_id}` : '-') }}
                </td>
                <td class="px-3 py-2.5 w-[40%] min-w-[11rem] max-w-0 truncate text-slate-500" :title="summary">{{ summary }}</td>
                <td class="px-3 py-2.5 pr-4 text-slate-500 whitespace-nowrap">{{ log.user_name || (log.user_id ? '삭제된 사용자' : '시스템') }}</td>
              </tr>
              <tr v-if="opened.has(log.id)" class="bg-slate-50">
                <td></td>
                <td colspan="6" class="px-3 pt-1 pb-4">
                  <dl class="grid grid-cols-[max-content_minmax(0,1fr)] gap-x-6 gap-y-1.5 rounded-lg border border-slate-200 bg-white px-4 py-3">
                    <template v-for="row in rows" :key="row.key">
                      <dt class="text-slate-400">{{ row.label }}</dt>
                      <dd class="break-words">
                        <template v-if="row.kind === 'changed'">
                          <span class="text-red-500 line-through opacity-70">{{ row.before }}</span>
                          <span class="mx-2 text-slate-400">→</span>
                          <span class="font-semibold text-emerald-600">{{ row.after }}</span>
                        </template>
                        <template v-else>
                          <span class="font-semibold text-slate-700">{{ row.after }}</span>
                          <span v-if="row.kind === 'unknown'" class="ml-2 text-xs text-slate-400">이전 값 기록 없음</span>
                        </template>
                      </dd>
                    </template>
                    <dt v-if="log.resource_id" class="text-slate-400">관리번호</dt>
                    <dd v-if="log.resource_id" class="text-slate-500">#{{ log.resource_id }}</dd>
                  </dl>
                  <p v-if="!rows.length" class="mt-2 text-slate-400">바뀐 값이 없습니다.</p>
                </td>
              </tr>
            </template>
          </tbody>
        </table>
      </div>
    </div>

    <!-- 페이지네이션 -->
    <AppPagination
      :current-page="currentPage"
      :total-pages="totalPages"
      :total-items="total"
      :limit="limit"
      @page-change="onPageChange"
      @limit-change="onLimitChange"
    />
  </div>
</template>

<script setup lang="ts">
import { computed, ref, onMounted } from 'vue'
import { ChevronRight } from '@lucide/vue'
import api from '@/utils/api'
import SortTh from '@/components/common/SortTh.vue'
import { nextSort, sortParams, type SortState } from '@/utils/sort'
import AppPagination from '@/components/common/AppPagination.vue'

const logs = ref<any[]>([])
const loading = ref(false)
const currentPage = ref(1)
const limit = ref(30)
const totalPages = ref(1)
const total = ref(0)

const filters = ref({
  resource_type: '',
  action: '',
  date_from: '',
  date_to: '',
})

onMounted(() => {
  fetchLogs()
})

async function fetchLogs() {
  loading.value = true
  try {
    const params: any = { page: currentPage.value, limit: limit.value }
    if (filters.value.resource_type) params.resource_type = filters.value.resource_type
    if (filters.value.action) params.action = filters.value.action
    if (filters.value.date_from) params.date_from = filters.value.date_from
    if (filters.value.date_to) params.date_to = filters.value.date_to
    Object.assign(params, sortParams(sort.value))

    const res = await api.get('/audit-logs', { params })
    logs.value = res.data.data || []
    opened.value = new Set()
    totalPages.value = res.data.meta?.total_pages || 1
    total.value = res.data.meta?.total || 0
  } catch (err) {
    console.error(err)
  } finally {
    loading.value = false
  }
}

function resetFilters() {
  filters.value = { resource_type: '', action: '', date_from: '', date_to: '' }
  currentPage.value = 1
  fetchLogs()
}

function onLimitChange(newLimit: number) {
  limit.value = newLimit
  currentPage.value = 1
  fetchLogs()
}

function onPageChange(page: number) {
  currentPage.value = page
  fetchLogs()
}

function actionBadge(action: string) {
  if (action === 'CREATE') return 'bg-emerald-100 text-emerald-700'
  if (action === 'UPDATE') return 'bg-blue-100 text-blue-700'
  if (action === 'DELETE') return 'bg-red-100 text-red-600'
  return 'bg-slate-100 text-slate-600'
}

function actionLabel(action: string) {
  const map: Record<string, string> = { CREATE: '등록', UPDATE: '수정', DELETE: '삭제', SEND: '메일 발송' }
  return map[action] || action
}

function formatDate(d: string) {
  if (!d) return '-'
  const t = new Date(d)
  const p = (n: number) => String(n).padStart(2, '0')
  return `${t.getFullYear()}-${p(t.getMonth() + 1)}-${p(t.getDate())} ${p(t.getHours())}:${p(t.getMinutes())}`
}

// ─── 접기/펼치기 ─────────────────────────────────────
const opened = ref(new Set<number>())
const allOpen = computed(() => logs.value.length > 0 && logs.value.every(l => opened.value.has(l.id)))
function toggle(id: number) {
  if (!opened.value.delete(id)) opened.value.add(id)
}
function toggleAll() {
  opened.value = new Set(allOpen.value ? [] : logs.value.map(l => l.id))
}

// ─── 기록을 읽기 쉬운 말로 ─────────────────────────────
const TYPE_LABEL: Record<string, string> = {
  CUSTOMER: '고객사', SERVER: '서버', SERVER_BULK: '서버(일괄)', PROJECT: '프로젝트', PART: '파트',
  PROJECT_ATTACHMENT: '첨부 문서', WARRANTY: '워런티', WARRANTY_LOOKUP: '워런티 조회 기록',
  PART_REPORT: '파트 재고 보고', USER: '사용자',
}
const FIELD_LABEL: Record<string, string> = {
  name: '이름', code: '코드', biz_no: '사업자번호', manager: '담당자', phone: '연락처', email: '이메일', status: '상태',
  account: '계정', role: '권한', model: '모델', category: '구분', part_number: '파트넘버', qty: '수량', usage_qty: '출고 수량',
  location: '위치', notes: '메모', serial_tag: '시리얼', serials: '시리얼', count: '건수', vendor: '제조사',
  project_id: '프로젝트 번호', customer_id: '고객사 번호', address_id: '납품주소 번호', po_number: 'PO 번호',
  po_amount: 'PO 금액', po_currency: '통화', po_delivery_date: 'PO 납기일', po_variance_note: 'PO 차이 메모',
  scheduled_date: '납품일정', in_date: '입고일', purchase_date: '구매일', warranty_end: '워런티 종료일',
  start_date: '시작일', end_date: '종료일', service_level: '지원 등급', source: '출처', lookup_id: '조회 번호', ids: '조회 번호',
  filename: '파일명', kind: '문서 종류', size: '파일 크기(바이트)', recipients: '받는 사람', item_count: '품목 수', period_key: '보고 구분',
  host_name: '호스트명', service_ip: '서비스 IP', mgmt_ip: '관리 IP', cpu_model: 'CPU', cpu_core: 'CPU 코어',
  mem_capacity: '메모리 용량', mem_gen: '메모리 규격', mem_qty: '메모리 수량', extra_parts: '추가 파트',
  bios_ver: 'BIOS 버전', idrac_ver: 'iDRAC 버전', raid_ver: 'RAID 버전', history: '이력',
  completion_checklist: '완료 체크리스트', completion_exemptions: '완료 예외 사유',
  synced_servers: '함께 변경된 서버', relinked_part_usages: '연결된 파트 출고',
}
const VALUE_LABEL: Record<string, Record<string, string>> = {
  status: {
    ACTIVE: '활성', INACTIVE: '비활성', WAITING: '대기', IN_PROGRESS: '진행중', COMPLETED: '완료',
    IN_STOCK: '재고', RESERVED: '예약', SCHEDULED: '납품예정', DELIVERED: '납품완료',
  },
  role: { ADMIN: '관리자', USER: '일반 사용자' },
}
// 자원의 값이 아니라 그 작업에서 생긴 결과라 이전 값이 없는 것이 정상인 항목
const RESULT_FIELDS = new Set(['usage_qty', 'synced_servers', 'relinked_part_usages', 'completion_exemptions', 'lookup_id', 'source', 'service_level'])
const HIDDEN = new Set(['id', 'created_at', 'updated_at'])

interface DetailRow { key: string; label: string; kind: 'value' | 'changed' | 'unknown'; before: string; after: string }

const isEmpty = (v: unknown) =>
  v === null || v === undefined || v === '' || (typeof v === 'object' && !Object.keys(v as object).length)

function formatValue(key: string, v: unknown): string {
  if (isEmpty(v)) return '없음'
  if (Array.isArray(v) && v.every(x => typeof x !== 'object')) return v.join(', ')
  if (typeof v === 'object') return JSON.stringify(v)
  return VALUE_LABEL[key]?.[String(v)] ?? String(v)
}

function detailRows(log: any): DetailRow[] {
  const before = log.before || {}
  const after = log.after || {}
  const row = (key: string, kind: DetailRow['kind'], b: unknown, a: unknown): DetailRow =>
    ({ key, label: FIELD_LABEL[key] || key, kind, before: formatValue(key, b), after: formatValue(key, a) })

  if (log.action !== 'UPDATE') {
    return Object.entries({ ...before, ...after })
      .filter(([k, v]) => !HIDDEN.has(k) && !isEmpty(v))
      .map(([k, v]) => row(k, 'value', null, v))
  }
  // 수정 요청에 담긴 항목만 본다. 이전 값이 기록되지 않은 항목은 '바뀜'으로 단정하지 않는다
  const rows = Object.keys(after).filter(k => !HIDDEN.has(k)).flatMap((k) => {
    if (k in before) {
      const same = (isEmpty(before[k]) && isEmpty(after[k])) || JSON.stringify(before[k]) === JSON.stringify(after[k])
      return same ? [] : [row(k, 'changed', before[k], after[k])]
    }
    if (isEmpty(after[k])) return []
    return [row(k, RESULT_FIELDS.has(k) ? 'value' : 'unknown', null, after[k])]
  })
  const order = { changed: 0, value: 1, unknown: 2 }
  return rows.sort((x, y) => order[x.kind] - order[y.kind])
}

function summarize(log: any, rows: DetailRow[]): string {
  if (log.action === 'UPDATE') {
    const known = rows.filter(r => r.kind !== 'unknown')
    if (known.length) return known.map(r => r.kind === 'changed' ? `${r.label} ${r.before} → ${r.after}` : `${r.label} ${r.after}`).join(' · ')
    return rows.length ? `${rows.length}개 항목 저장` : '바뀐 값 없음'
  }
  // 대상 칸에 이미 나온 이름은 빼고 보여 준다
  return rows.filter(r => r.after !== log.resource_label && r.key !== 'lookup_id' && r.key !== 'ids')
    .map(r => `${r.label} ${r.after}`).join(' · ') || '-'
}

const views = computed(() => logs.value.map((log) => {
  const rows = detailRows(log)
  return { log, rows, summary: summarize(log, rows) }
}))

// ─── 열 정렬 (서버에서 정렬, 머리글을 누를 때마다 오름/내림 전환) ───
const sort = ref<SortState>({ key: null, order: 'asc' })
function onSort(field: string) {
  sort.value = nextSort(sort.value, field)
  currentPage.value = 1
  fetchLogs()
}
</script>
