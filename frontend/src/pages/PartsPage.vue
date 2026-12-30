<template>
  <div class="space-y-6 font-sans">
    <!-- Header Page Banner -->
    <div class="flex items-center justify-between select-none">
      <div>
        <h1 class="text-xl font-bold text-slate-800">부품(파트) 재고 관리</h1>
        <p class="text-xs text-slate-400 mt-1">부품 재고 및 출고 이력 제어</p>
      </div>
      <div class="flex gap-2">
        <AppButton variant="secondary" class="text-xs" :loading="downloadLoading" @click="downloadReport">
          <svg class="h-4 w-4 mr-1" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16v2a2 2 0 002 2h12a2 2 0 002-2v-2M7 10l5 5m0 0l5-5m-5 5V4" />
          </svg>
          엑셀 다운로드
        </AppButton>
        <AppButton v-if="authStore.isAdmin" variant="secondary" class="text-xs" @click="openReportModal">
          <svg class="h-4 w-4 mr-1" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
          </svg>
          재고 보고 메일
        </AppButton>
        <AppButton variant="primary" class="text-xs" @click="openCreateModal">
          <svg class="h-4 w-4 mr-1" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4" />
          </svg>
          신규 파트 추가
        </AppButton>
      </div>
    </div>

    <!-- Search / Filter bar -->
    <div class="bg-white p-4 rounded-lg border border-slate-200 shadow-sm flex flex-col sm:flex-row items-center justify-between gap-4 select-none">
      <div class="w-full sm:max-w-xs">
        <AppSearch v-model="search" placeholder="파트 모델명 또는 위치 검색..." @search="handleSearch" />
      </div>
      
      <!-- Project Filter -->
      <div class="flex items-center gap-2">
        <span class="text-xs text-slate-400 font-semibold">프로젝트:</span>
        <select 
          v-model="projectFilter" 
          class="text-xs font-semibold bg-white border border-slate-300 rounded px-2.5 py-1.5 focus:outline-none focus:ring-1 focus:ring-blue-500 max-w-[190px]"
          @change="fetchParts"
        >
          <option value="">전체 프로젝트</option>
          <option v-for="p in activeProjects" :key="p.id" :value="p.id">
            {{ p.name }}
          </option>
        </select>
      </div>
    </div>

    <!-- Master Data Table -->
    <AppTable 
      :columns="columns" 
      :items="parts" 
      :loading="loading"
      @sort="handleSort"
    >
      <template #model="{ item }">
        <span 
          class="block min-w-[14rem] max-w-[26rem] whitespace-normal break-keep font-semibold text-blue-600 cursor-pointer hover:underline"
          @click="viewPartHistory(item.id)"
        >
          {{ item.model }}
        </span>
      </template>
      <template #qty="{ item }">
        <span class="font-bold text-slate-800">{{ item.qty }} 개</span>
      </template>
      <template #status="{ item }">
        <AppBadge :status="item.status" />
      </template>
      <template #project_id="{ item }">
        <span class="block min-w-[10rem] max-w-[20rem] whitespace-normal break-keep text-xs text-slate-500 font-medium">
          {{ getProjectName(item.project_id) }}
        </span>
      </template>
      <template #actions="{ item }">
        <div class="flex items-center gap-2">
          <!-- Add incoming stock trigger -->
          <AppButton variant="secondary" class="px-2 py-1 text-2xs bg-blue-50 text-blue-700 hover:bg-blue-100 border-blue-300" @click="openAddStockModal(item)">입고 추가</AppButton>
          <!-- Register part usage trigger -->
          <AppButton variant="secondary" class="px-2 py-1 text-2xs bg-emerald-50 text-emerald-700 hover:bg-emerald-100 border-emerald-300" @click="openUsageModal(item)">사용등록</AppButton>
          <AppButton variant="secondary" class="px-2.5 py-1 text-2xs" @click="openEditModal(item)">수정</AppButton>
          <AppButton variant="danger-soft" class="px-2.5 py-1 text-2xs" @click="handleDelete(item.id)">삭제</AppButton>
        </div>
      </template>
    </AppTable>

    <!-- Pagination -->
    <AppPagination 
      :current-page="page" 
      :total-pages="totalPages" 
      :total-items="totalItems" 
      :limit="limit"
      @page-change="handlePageChange"
      @limit-change="handleLimitChange"
    />

    <!-- 1. Create/Edit Part Modal -->
    <AppModal 
      :is-open="isModalOpen" 
      :title="isEditMode ? '파트 정보 수정' : '신규 파트 추가'" 
      size="md" 
      @close="closeModal"
    >
      <form class="space-y-4 text-xs font-sans" @submit.prevent="submitForm">
        <!-- Model -->
        <div>
          <label class="block font-semibold text-slate-500 mb-1">부품 모델명 *</label>
          <input type="text" required v-model="form.model" placeholder="예: 1.92TB SATA 2.5 SSD" class="block w-full px-3 py-2 border border-slate-300 rounded-md focus:outline-none" />
        </div>
        <!-- Part Number -->
        <div>
          <label class="block font-semibold text-slate-500 mb-1">파트넘버</label>
          <input type="text" v-model="form.part_number" placeholder="예: MZ7L31T9HBLT-00A07" class="block w-full px-3 py-2 border border-slate-300 rounded-md focus:outline-none" />
        </div>
        <!-- Category -->
        <div>
          <label class="block font-semibold text-slate-500 mb-1">카테고리</label>
          <select
            v-model="categorySelect"
            class="block w-full px-3 py-2 border border-slate-300 rounded-md bg-white text-slate-900 focus:outline-none"
            @change="onCategorySelectChange"
          >
            <option v-for="c in categoryOptions" :key="c" :value="c">{{ c }}</option>
            <option value="__custom__">+ 직접 입력</option>
          </select>
          <input
            v-if="categorySelect === '__custom__'"
            type="text"
            v-model="form.category"
            placeholder="예: HBA, TRANSCEIVER"
            class="block w-full mt-2 px-3 py-2 border border-slate-300 rounded-md"
          />
        </div>
        <!-- Qty -->
        <div>
          <label class="block font-semibold text-slate-500 mb-1">입고 수량 *</label>
          <input type="number" required v-model="form.qty" :disabled="isEditMode" class="block w-full px-3 py-2 border border-slate-300 rounded-md" />
        </div>
        <!-- Status -->
        <div>
          <label class="block font-semibold text-slate-500 mb-1">상태</label>
          <select v-model="form.status" class="block w-full px-3 py-2 border border-slate-300 rounded-md bg-white text-slate-900 focus:outline-none">
            <option value="IN_STOCK">재고 (IN_STOCK)</option>
            <option value="RMA">RMA</option>
          </select>
        </div>
        <!-- Purchase Date -->
        <div>
          <label class="block font-semibold text-slate-500 mb-1">구매일자</label>
          <input type="date" v-model="form.purchase_date" class="block w-full px-3 py-2 border border-slate-300 rounded-md" />
        </div>
        <!-- Location -->
        <div>
          <label class="block font-semibold text-slate-500 mb-1">보관 위치</label>
          <input type="text" v-model="form.location" placeholder="본사 2층 자산창고 A-3" class="block w-full px-3 py-2 border border-slate-300 rounded-md" />
        </div>
        <!-- Notes -->
        <div>
          <label class="block font-semibold text-slate-500 mb-1">비고</label>
          <textarea v-model="form.notes" rows="2" placeholder="특이사항을 입력하세요" class="block w-full px-3 py-2 border border-slate-300 rounded-md"></textarea>
        </div>
        <!-- Project Mapping -->
        <div>
          <label class="block font-semibold text-slate-500 mb-1">프로젝트 할당</label>
          <select v-model="form.project_id" class="block w-full px-3 py-2 border border-slate-300 rounded-md bg-white text-slate-900">
            <option :value="null">미할당 (가용 파트)</option>
            <option v-for="p in activeProjects" :key="p.id" :value="p.id">{{ p.name }}</option>
          </select>
        </div>
      </form>
      <template #footer>
        <AppButton variant="secondary" @click="closeModal">취소</AppButton>
        <AppButton variant="primary" :loading="submitLoading" @click="submitForm">확인</AppButton>
      </template>
    </AppModal>

    <!-- 2. Part Usage Modal -->
    <AppModal 
      :is-open="isUsageModalOpen" 
      title="부품(파트) 출고/사용 내역 등록" 
      size="md" 
      @close="closeUsageModal"
    >
      <form class="space-y-4 text-xs font-sans" @submit.prevent="submitUsage">
        <div class="bg-slate-50 p-3 rounded border border-slate-200 font-semibold text-slate-700">
          대상 부품: {{ selectedPart?.model }} (보유 재고: {{ selectedPart?.qty }}개)
        </div>
        <!-- Customer -->
        <div>
          <label class="block font-semibold text-slate-500 mb-1">출고 납품 고객사 *</label>
          <select required v-model="usageForm.customer_id" class="block w-full px-3 py-2 border border-slate-300 rounded-md bg-white text-slate-900">
            <option value="" disabled>고객사를 선택하세요</option>
            <option v-for="c in activeCustomers" :key="c.id" :value="c.id">{{ c.name }}</option>
          </select>
        </div>
        <!-- Qty -->
        <div>
          <label class="block font-semibold text-slate-500 mb-1">사용 출고 수량 *</label>
          <input type="number" required v-model="usageForm.qty" class="block w-full px-3 py-2 border border-slate-300 rounded-md" />
        </div>
        <!-- PO/PR Number (기존 프로젝트 검색 선택 또는 Percall 직접 입력) -->
        <div class="relative">
          <label class="block font-semibold text-slate-500 mb-1">PO/PR 번호</label>
          <input
            type="text"
            v-model="usageForm.po_number"
            placeholder="PO 번호 검색 또는 Percall 시 직접 입력"
            class="block w-full px-3 py-2 border border-slate-300 rounded-md"
            @input="onPoSearchInput"
            @focus="showPoDropdown = poSearchResults.length > 0"
          />
          <ul
            v-if="showPoDropdown"
            class="absolute z-10 mt-1 w-full bg-white border border-slate-200 rounded-md shadow-lg max-h-40 overflow-y-auto"
          >
            <li
              v-for="p in poSearchResults"
              :key="p.id"
              class="px-3 py-2 hover:bg-blue-50 cursor-pointer"
              @click="selectPoProject(p)"
            >
              <div class="font-mono font-semibold text-slate-700">{{ p.po_number }}</div>
              <div class="text-3xs text-slate-400">{{ p.name }} · {{ getProjectCustomerName(p.customer_id) }}</div>
            </li>
            <li v-if="poSearchResults.length === 0" class="px-3 py-2 text-slate-400">
              일치하는 PO 프로젝트가 아직 없습니다. 이 번호 그대로 등록하면 나중에 같은 PO의 프로젝트가 등록될 때 자동으로 연결됩니다.
              (대소문자·띄어쓰기는 달라도 됩니다)
            </li>
          </ul>
        </div>
        <!-- Location -->
        <div>
          <label class="block font-semibold text-slate-500 mb-1">납품 상세 주소/위치</label>
          <input type="text" v-model="usageForm.location" placeholder="수원 전산실 3층 A열" class="block w-full px-3 py-2 border border-slate-300 rounded-md" />
        </div>
        <!-- Reason -->
        <div>
          <label class="block font-semibold text-slate-500 mb-1">출고 및 장착 사유</label>
          <input type="text" v-model="usageForm.reason" placeholder="서버 용량 증설 건" class="block w-full px-3 py-2 border border-slate-300 rounded-md" />
        </div>
      </form>
      <template #footer>
        <AppButton variant="secondary" @click="closeUsageModal">취소</AppButton>
        <AppButton variant="primary" :loading="submitLoading" @click="submitUsage">출고 등록</AppButton>
      </template>
    </AppModal>

    <!-- 2b. Add Stock (입고 추가) Modal -->
    <AppModal
      :is-open="isAddStockModalOpen"
      title="파트 입고 수량 추가"
      size="md"
      @close="closeAddStockModal"
    >
      <form class="space-y-4 text-xs font-sans" @submit.prevent="submitAddStock">
        <div class="bg-slate-50 p-3 rounded border border-slate-200 font-semibold text-slate-700">
          대상 부품: {{ selectedPart?.model }} (현재 보유: {{ selectedPart?.qty }}개)
        </div>
        <div>
          <label class="block font-semibold text-slate-500 mb-1">추가 입고 수량 *</label>
          <input type="number" required min="1" v-model="addStockForm.qty" class="block w-full px-3 py-2 border border-slate-300 rounded-md" />
        </div>
        <div>
          <label class="block font-semibold text-slate-500 mb-1">사유/비고</label>
          <input type="text" v-model="addStockForm.reason" placeholder="추가 입고 (구매/반품 등)" class="block w-full px-3 py-2 border border-slate-300 rounded-md" />
        </div>
        <p class="text-3xs text-slate-400">
          관리자 승인 후 재고 수량에 반영됩니다 (승인 관리 화면에서 확인 가능).
        </p>
      </form>
      <template #footer>
        <AppButton variant="secondary" @click="closeAddStockModal">취소</AppButton>
        <AppButton variant="primary" :loading="submitLoading" @click="submitAddStock">입고 승인 요청</AppButton>
      </template>
    </AppModal>

    <!-- 2c. 분기 재고 보고 메일 (관리자) -->
    <AppModal
      :is-open="isReportModalOpen"
      title="분기 파트 재고 보고 메일"
      size="md"
      @close="isReportModalOpen = false"
    >
      <div class="space-y-4 text-xs font-sans">
        <div v-if="reportLoading" class="text-slate-400">불러오는 중...</div>
        <template v-else-if="reportStatus">
          <div
            v-if="!reportStatus.smtp_configured"
            class="p-3 rounded border border-amber-300 bg-amber-50 text-amber-800"
          >
            메일 서버(SMTP) 설정이 없어 발송이 꺼져 있습니다. Portainer 스택 환경변수에 SMTP_HOST 등을 넣고 재배포하세요.
          </div>
          <div
            v-else-if="!reportStatus.enabled"
            class="p-3 rounded border border-slate-300 bg-slate-50 text-slate-600"
          >
            정기 발송이 꺼져 있습니다 (PART_REPORT_ENABLED=false). 수동 발송은 가능합니다.
          </div>
          <dl class="grid grid-cols-[7rem_1fr] gap-y-2">
            <dt class="font-semibold text-slate-500">받는 사람</dt>
            <dd class="text-slate-800">{{ reportStatus.recipients.join(', ') || '-' }}</dd>
            <dt class="font-semibold text-slate-500">발송 일정</dt>
            <dd class="text-slate-800">3·6·9·12월 마지막 금요일 (재고·RMA 등 전체 상태 집계, xlsx 첨부)</dd>
            <dt class="font-semibold text-slate-500">다음 발송</dt>
            <dd class="text-slate-800">{{ formatDateTime(reportStatus.next_scheduled_at) }}</dd>
          </dl>
          <div>
            <div class="font-semibold text-slate-500 mb-1">최근 발송 기록</div>
            <div v-if="reportStatus.recent.length === 0" class="text-slate-400">아직 발송 기록이 없습니다.</div>
            <ul v-else class="divide-y divide-slate-100 border border-slate-200 rounded">
              <li v-for="r in reportStatus.recent" :key="r.period_key" class="px-3 py-2 flex items-start justify-between gap-3">
                <div>
                  <div class="font-mono text-slate-700">{{ r.period_key.startsWith('MANUAL') ? '수동 발송' : r.period_key }}</div>
                  <div class="text-3xs text-slate-400">{{ formatDateTime(r.sent_at || r.created_at) }} · {{ r.item_count }}개 품목</div>
                  <div v-if="r.error" class="text-3xs text-red-600 break-all">{{ r.error }}</div>
                </div>
                <span
                  :class="[
                    'px-2 py-0.5 rounded font-semibold shrink-0',
                    r.status === 'SENT' ? 'bg-emerald-100 text-emerald-700'
                      : r.status === 'FAILED' ? 'bg-red-100 text-red-600' : 'bg-slate-100 text-slate-600'
                  ]"
                >{{ r.status === 'SENT' ? '발송됨' : r.status === 'FAILED' ? '실패' : '발송 중' }}</span>
              </li>
            </ul>
          </div>
        </template>
      </div>
      <template #footer>
        <AppButton variant="secondary" @click="isReportModalOpen = false">닫기</AppButton>
        <AppButton
          variant="primary"
          :loading="sendLoading"
          :disabled="!reportStatus?.smtp_configured"
          @click="sendReportNow"
        >지금 발송</AppButton>
      </template>
    </AppModal>

    <!-- 3. Part History / Detail Modal -->
    <PartHistoryModal 
      v-if="isHistoryOpen && currentPartId" 
      :is-open="isHistoryOpen" 
      :part-id="currentPartId" 
      @close="closePartHistory"
      @updated="fetchParts"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import api from '@/utils/api'
import { useUiStore } from '@/stores/ui'
import { useAuthStore } from '@/stores/auth'
import AppButton from '@/components/common/AppButton.vue'
import AppBadge from '@/components/common/AppBadge.vue'
import AppTable from '@/components/common/AppTable.vue'
import type { ColumnDefinition } from '@/components/common/AppTable.vue'
import AppSearch from '@/components/common/AppSearch.vue'
import AppPagination from '@/components/common/AppPagination.vue'
import AppModal from '@/components/common/AppModal.vue'
import PartHistoryModal from '@/components/domain/PartHistoryModal.vue'

const route = useRoute()
const uiStore = useUiStore()
const authStore = useAuthStore()

const parts = ref<any[]>([])
const activeProjects = ref<any[]>([])
const activeCustomers = ref<any[]>([])
const loading = ref(false)
const submitLoading = ref(false)

// Query filters
const search = ref('')
const projectFilter = ref('')
const page = ref(1)
const limit = ref(10)
const totalPages = ref(1)
const totalItems = ref(0)
const sortField = ref('')
const sortOrder = ref<'asc' | 'desc'>('asc')

const columns: ColumnDefinition[] = [
  { key: 'category', label: '구분', sortable: true },
  { key: 'model', label: '부품 모델명', sortable: true },
  { key: 'part_number', label: '파트넘버', sortable: true },
  { key: 'qty', label: '보유 수량', sortable: true },
  { key: 'status', label: '상태', sortable: true },
  { key: 'location', label: '보관 위치', sortable: true },
  { key: 'project_id', label: '할당 프로젝트' },
  { key: 'actions', label: '관리' }
]

// Modal & Form State
const isModalOpen = ref(false)
const isEditMode = ref(false)
const currentEditId = ref<number | null>(null)
const DEFAULT_CATEGORY_OPTIONS = ['DISK', 'CPU', 'MEM', 'NIC', 'PSU', 'GPU', 'PART']
const categoryOptions = ref<string[]>([...DEFAULT_CATEGORY_OPTIONS])

async function fetchCategoryOptions() {
  try {
    const res = await api.get('/parts/categories')
    const fetched: string[] = res.data.data || []
    categoryOptions.value = [...new Set([...DEFAULT_CATEGORY_OPTIONS, ...fetched])]
  } catch (error) {
    console.error('카테고리 목록 조회 실패:', error)
  }
}
const categorySelect = ref('PART')
const form = ref<any>({
  model: '',
  part_number: '',
  category: 'PART',
  qty: 0,
  status: 'IN_STOCK',
  purchase_date: '',
  location: '',
  notes: '',
  project_id: null
})

function onCategorySelectChange() {
  if (categorySelect.value !== '__custom__') {
    form.value.category = categorySelect.value
  } else {
    form.value.category = ''
  }
}

// Usage Modal state
const isUsageModalOpen = ref(false)
const selectedPart = ref<any>(null)
const usageForm = ref<any>({
  qty: 1,
  customer_id: '',
  location: '',
  reason: '',
  po_number: ''
})

// PO/PR search-select (기존 프로젝트에 파트 추가 장착하는 경우)
const poSearchResults = ref<any[]>([])
const showPoDropdown = ref(false)
let poSearchDebounce: ReturnType<typeof setTimeout> | null = null

function getProjectCustomerName(customerId: number) {
  const c = activeCustomers.value.find(item => item.id === customerId)
  return c ? c.name : `고객사(ID:${customerId})`
}

function onPoSearchInput() {
  if (poSearchDebounce) clearTimeout(poSearchDebounce)
  const query = usageForm.value.po_number.trim()
  if (!query) {
    poSearchResults.value = []
    showPoDropdown.value = false
    return
  }
  poSearchDebounce = setTimeout(async () => {
    try {
      const res = await api.get('/projects', { params: { search: query, limit: 10 } })
      poSearchResults.value = res.data.data
      showPoDropdown.value = true
    } catch (error) {
      console.error('PO 검색 실패:', error)
    }
  }, 300)
}

function selectPoProject(project: any) {
  usageForm.value.po_number = project.po_number
  usageForm.value.customer_id = project.customer_id
  showPoDropdown.value = false
}

// History modal state
const isHistoryOpen = ref(false)
const currentPartId = ref<number | null>(null)

onMounted(() => {
  applyRouteQuery()
  fetchParts()
  fetchActiveProjects()
  fetchActiveCustomers()
  fetchCategoryOptions()
})

// 대시보드 등에서 넘어올 때 URL 쿼리(search)를 초기 검색어로 반영한다.
function applyRouteQuery() {
  const q = route.query
  if (typeof q.search === 'string' && q.search) search.value = q.search
}

async function fetchParts() {
  loading.value = true
  try {
    let url = `/parts?page=${page.value}&limit=${limit.value}`
    if (search.value) url += `&search=${encodeURIComponent(search.value)}`
    if (sortField.value) url += `&sort=${sortField.value}&order=${sortOrder.value}`
    
    const res = await api.get(url)
    let data = res.data.data
    
    // Project filter (local bypass)
    if (projectFilter.value) {
      data = data.filter((p: any) => p.project_id === Number(projectFilter.value))
    }
    
    parts.value = data
    
    const meta = res.data.meta
    if (meta) {
      totalItems.value = meta.total
      totalPages.value = meta.total_pages
    }
  } catch (error) {
    console.error(error)
    uiStore.addToast('파트 재고 조회 실패', 'error')
  } finally {
    loading.value = false
  }
}

async function fetchActiveProjects() {
  try {
    const res = await api.get('/projects?limit=100')
    activeProjects.value = res.data.data
  } catch (error) {
    console.error(error)
  }
}

async function fetchActiveCustomers() {
  try {
    const res = await api.get('/customers?limit=100&status=ACTIVE')
    activeCustomers.value = res.data.data
  } catch (error) {
    console.error(error)
  }
}

function getProjectName(projId: number | null) {
  if (!projId) return '미할당 (가용파트)'
  const p = activeProjects.value.find(item => item.id === projId)
  return p ? p.name : `프로젝트(ID:${projId})`
}

function handleSearch(val: string) {
  search.value = val
  page.value = 1
  fetchParts()
}

function handlePageChange(newPage: number) {
  page.value = newPage
  fetchParts()
}

function handleLimitChange(newLimit: number) {
  limit.value = newLimit
  page.value = 1
  fetchParts()
}

// 열 머리글 클릭 정렬 — 서버에서 정렬하므로 페이지를 넘겨도 순서가 이어진다
function handleSort(payload: { key: string; order: 'asc' | 'desc' }) {
  sortField.value = payload.key
  sortOrder.value = payload.order
  page.value = 1
  fetchParts()
}

// 엑셀 다운로드 (분기 보고 메일 첨부와 같은 파일)
const downloadLoading = ref(false)

async function downloadReport() {
  downloadLoading.value = true
  try {
    const res = await api.get('/parts/report/xlsx', { responseType: 'blob' })
    const disposition: string = res.headers['content-disposition'] || ''
    const match = disposition.match(/filename\*=UTF-8''([^;]+)/)
    const filename = match?.[1] ? decodeURIComponent(match[1]) : 'AMS_파트재고.xlsx'
    const a = document.createElement('a')
    a.href = URL.createObjectURL(res.data)
    a.download = filename
    a.click()
    URL.revokeObjectURL(a.href)
  } catch (error) {
    console.error(error)
    uiStore.addToast('엑셀 다운로드 실패', 'error')
  } finally {
    downloadLoading.value = false
  }
}

// 분기 재고 보고 메일 (관리자)
const isReportModalOpen = ref(false)
const reportLoading = ref(false)
const sendLoading = ref(false)
const reportStatus = ref<any>(null)

async function fetchReportStatus() {
  reportLoading.value = true
  try {
    const res = await api.get('/parts/report/status')
    reportStatus.value = res.data.data
  } catch (error) {
    console.error(error)
    uiStore.addToast('보고 메일 상태 조회 실패', 'error')
  } finally {
    reportLoading.value = false
  }
}

function openReportModal() {
  isReportModalOpen.value = true
  fetchReportStatus()
}

async function sendReportNow() {
  const to = reportStatus.value?.recipients?.join(', ') || ''
  if (!confirm(`현재 파트 재고 보고서를 ${to} 로 지금 보낼까요?`)) return
  sendLoading.value = true
  try {
    const res = await api.post('/parts/report/send')
    uiStore.addToast(`보고 메일을 보냈습니다 (${res.data.data.item_count}개 품목).`, 'success')
  } catch (error: any) {
    console.error(error)
    uiStore.addToast(error.response?.data?.detail || '보고 메일 발송 실패', 'error')
  } finally {
    sendLoading.value = false
    fetchReportStatus()
  }
}

function formatDateTime(d: string | null) {
  if (!d) return '-'
  return new Date(d).toLocaleString('ko-KR', {
    year: 'numeric', month: '2-digit', day: '2-digit', weekday: 'short', hour: '2-digit', minute: '2-digit'
  })
}

// Single edit workflow
function openCreateModal() {
  isEditMode.value = false
  currentEditId.value = null
  categorySelect.value = 'PART'
  form.value = {
    model: '',
    part_number: '',
    category: 'PART',
    qty: 1,
    status: 'IN_STOCK',
    purchase_date: new Date().toISOString().substring(0, 10),
    location: '',
    notes: '',
    project_id: null
  }
  isModalOpen.value = true
}

function openEditModal(item: any) {
  isEditMode.value = true
  currentEditId.value = item.id
  const category = item.category || 'PART'
  categorySelect.value = categoryOptions.value.includes(category) ? category : '__custom__'
  form.value = {
    model: item.model,
    part_number: item.part_number || '',
    category,
    qty: item.qty,
    status: item.status,
    purchase_date: item.purchase_date || '',
    location: item.location || '',
    notes: item.notes || '',
    project_id: item.project_id
  }
  isModalOpen.value = true
}

function closeModal() {
  isModalOpen.value = false
}

async function submitForm() {
  submitLoading.value = true
  try {
    const payload = { ...form.value }
    if (!payload.purchase_date) delete payload.purchase_date
    
    if (isEditMode.value && currentEditId.value) {
      await api.patch(`/parts/${currentEditId.value}`, payload)
      uiStore.addToast('파트 정보가 변경되었습니다.', 'success')
    } else {
      await api.post('/parts', payload)
      uiStore.addToast('신규 부품이 안전하게 등록되었습니다.', 'success')
    }
    closeModal()
    fetchParts()
    fetchCategoryOptions()
  } catch (error: any) {
    console.error(error)
    const errDetail = error.response?.data?.detail || '파트 등록 실패'
    uiStore.addToast(errDetail, 'error')
  } finally {
    submitLoading.value = false
  }
}

// Usage workflow
function openUsageModal(item: any) {
  selectedPart.value = item
  usageForm.value = {
    qty: 1,
    customer_id: '',
    location: '',
    reason: '',
    po_number: ''
  }
  poSearchResults.value = []
  showPoDropdown.value = false
  isUsageModalOpen.value = true
}

function closeUsageModal() {
  isUsageModalOpen.value = false
  selectedPart.value = null
}

async function submitUsage() {
  if (!usageForm.value.customer_id) {
    uiStore.addToast('고객사를 지정해 주세요.', 'warning')
    return
  }
  if (usageForm.value.qty > selectedPart.value.qty) {
    uiStore.addToast('출고 수량이 재고 수량보다 많습니다.', 'warning')
    return
  }

  submitLoading.value = true
  try {
    const res = await api.post(`/parts/${selectedPart.value.id}/usage`, usageForm.value)
    if (res.data.data) {
      uiStore.addToast('출고 승인 요청이 접수되었습니다. 관리자 승인 후 재고에 반영됩니다.', 'success')
      closeUsageModal()
      fetchParts()
    }
  } catch (error: any) {
    console.error(error)
    const errDetail = error.response?.data?.detail || '출고 등록 실패'
    uiStore.addToast(errDetail, 'error')
  } finally {
    submitLoading.value = false
  }
}

// Add Stock (입고 추가) workflow — 기존 "재고 수량 보정" 결재 경로를 재사용
const isAddStockModalOpen = ref(false)
const addStockForm = ref<any>({ qty: 1, reason: '' })

function openAddStockModal(item: any) {
  selectedPart.value = item
  addStockForm.value = { qty: 1, reason: '' }
  isAddStockModalOpen.value = true
}

function closeAddStockModal() {
  isAddStockModalOpen.value = false
  selectedPart.value = null
}

async function submitAddStock() {
  const addQty = Number(addStockForm.value.qty)
  if (!addQty || addQty <= 0) {
    uiStore.addToast('1개 이상의 추가 수량을 입력해 주세요.', 'warning')
    return
  }

  submitLoading.value = true
  try {
    const targetQty = selectedPart.value.qty + addQty
    const reason = addStockForm.value.reason || `입고 추가 (+${addQty}개)`
    await api.patch(`/parts/${selectedPart.value.id}/qty`, null, {
      params: { target_qty: targetQty, reason }
    })
    uiStore.addToast('입고 승인 요청이 접수되었습니다. 관리자 승인 후 재고에 반영됩니다.', 'success')
    closeAddStockModal()
    fetchParts()
  } catch (error: any) {
    console.error(error)
    const errDetail = error.response?.data?.detail || '입고 추가 요청 실패'
    uiStore.addToast(errDetail, 'error')
  } finally {
    submitLoading.value = false
  }
}

// History workflow
function viewPartHistory(id: number) {
  currentPartId.value = id
  isHistoryOpen.value = true
}

function closePartHistory() {
  isHistoryOpen.value = false
  currentPartId.value = null
}

async function handleDelete(id: number) {
  if (!confirm('정말로 이 부품 자산을 삭제하시겠습니까? (Soft Delete)')) return
  try {
    await api.delete(`/parts/${id}`)
    uiStore.addToast('부품이 목록에서 안전하게 삭제되었습니다.', 'success')
    fetchParts()
  } catch (error) {
    console.error(error)
    uiStore.addToast('부품 삭제 실패', 'error')
  }
}
</script>
