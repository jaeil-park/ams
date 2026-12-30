<template>
  <div class="space-y-6 font-sans">
    <!-- Header Page Banner -->
    <div class="flex items-center justify-between select-none">
      <div>
        <h1 class="text-xl font-bold text-slate-800">프로젝트 관리</h1>
        <p class="text-xs text-slate-400 mt-1">AMS 연동 프로젝트 및 납품처 정보</p>
      </div>
      <AppButton variant="primary" class="text-xs" @click="openCreateModal">
        <svg class="h-4 w-4 mr-1" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4" />
        </svg>
        프로젝트 등록
      </AppButton>
    </div>

    <!-- 진행상태 탭 -->
    <div class="bg-white rounded-lg border border-slate-200 shadow-sm">
      <AppTabs v-model="statusFilter" :tabs="projectTabs" @update:model-value="handleTabChange" />

      <!-- Search / Filter bar -->
      <div class="p-4 flex flex-col sm:flex-row items-center justify-between gap-4 select-none">
        <div class="w-full sm:max-w-xs">
          <AppSearch v-model="search" placeholder="프로젝트명 또는 PO 번호 검색..." @search="handleSearch" />
        </div>

        <div class="flex items-center gap-4">
        <!-- Year Filter (납품일정 기준, 비어 있으면 등록일) -->
        <div class="flex items-center gap-2">
          <span class="text-xs text-slate-400 font-semibold" title="납품일정 기준 (납품일정이 없으면 등록일)">연도:</span>
          <select
            v-model="yearFilter"
            class="text-xs font-semibold bg-white border border-slate-300 rounded px-2.5 py-1.5 focus:outline-none focus:ring-1 focus:ring-blue-500"
            @change="handleSearch(search)"
          >
            <option value="">전체 연도</option>
            <option v-for="y in yearOptions" :key="y" :value="String(y)">{{ y }}년</option>
          </select>
        </div>

        <!-- Customer Filter -->
        <div class="flex items-center gap-2">
          <span class="text-xs text-slate-400 font-semibold">고객사:</span>
          <select
            v-model="customerFilter"
            class="text-xs font-semibold bg-white border border-slate-300 rounded px-2.5 py-1.5 focus:outline-none focus:ring-1 focus:ring-blue-500 max-w-[190px]"
            @change="handleSearch(search)"
          >
            <option value="">전체 고객사</option>
            <option v-for="c in activeCustomers" :key="c.id" :value="c.id">
              {{ c.name }}
            </option>
          </select>
        </div>
        </div>
      </div>
    </div>

    <!-- Master Table with Accordion Panel -->
    <div class="overflow-x-auto rounded-lg border border-slate-200 shadow-sm bg-white">
      <table class="min-w-full divide-y divide-slate-200 text-sm">
        <thead class="bg-slate-50 select-none">
          <tr>
            <th class="px-4 py-3 w-10"></th>
            <SortTh field="po_number" :state="sort" class="px-4 py-3 text-left font-semibold text-slate-500 uppercase tracking-wider text-xs" @sort="onSort">PO 번호</SortTh>
            <SortTh field="name" :state="sort" class="px-4 py-3 text-left font-semibold text-slate-500 uppercase tracking-wider text-xs" @sort="onSort">프로젝트명</SortTh>
            <SortTh field="customer" :state="sort" class="px-4 py-3 text-left font-semibold text-slate-500 uppercase tracking-wider text-xs" @sort="onSort">고객사</SortTh>
            <SortTh field="manager" :state="sort" class="px-4 py-3 text-left font-semibold text-slate-500 uppercase tracking-wider text-xs" @sort="onSort">담당자/연락처</SortTh>
            <SortTh field="scheduled_date" :state="sort" class="px-4 py-3 text-left font-semibold text-slate-500 uppercase tracking-wider text-xs" @sort="onSort">납품일정</SortTh>
            <SortTh field="status" :state="sort" class="px-4 py-3 text-left font-semibold text-slate-500 uppercase tracking-wider text-xs" @sort="onSort">상태</SortTh>
            <th class="px-4 py-3 text-left font-semibold text-slate-500 uppercase tracking-wider text-xs">관리</th>
          </tr>
        </thead>
        <tbody class="divide-y divide-slate-200 bg-white">
          <tr v-if="loading">
            <td colspan="8" class="px-6 py-12 text-center text-slate-400">데이터를 불러오는 중...</td>
          </tr>
          <tr v-else-if="projects.length === 0">
            <td colspan="8" class="px-6 py-12 text-center text-slate-400">조회된 프로젝트가 없습니다.</td>
          </tr>
          <template v-else v-for="proj in projects" :key="proj.id">
            <!-- Master Row -->
            <tr class="hover:bg-slate-50 transition-colors">
              <td class="px-4 py-2.5 text-center">
                <button 
                  type="button" 
                  class="text-slate-400 hover:text-slate-600 transition-colors focus:outline-none"
                  @click="toggleRow(proj.id)"
                >
                  <svg 
                    :class="['h-4 w-4 transform transition-transform duration-200', expandedRows.includes(proj.id) ? 'rotate-90' : '']"
                    fill="none" 
                    viewBox="0 0 24 24" 
                    stroke="currentColor"
                  >
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
                  </svg>
                </button>
              </td>
              <td class="px-4 py-2.5">
                <button
                  type="button"
                  class="font-mono font-bold text-blue-600 hover:underline focus:outline-none whitespace-nowrap"
                  title="클릭하면 상세 정보와 첨부 PO 문서를 볼 수 있습니다"
                  @click="openDetailModal(proj)"
                >
                  {{ proj.po_number }}
                </button>
                <span
                  v-if="isInternalPo(proj.po_number)"
                  class="ml-1.5 px-1.5 py-0.5 rounded text-4xs font-bold bg-slate-100 text-slate-500 align-middle whitespace-nowrap inline-block"
                  title="PO 미발행으로 등록된 건입니다 (내부 관리번호). PO를 받아 첨부하면 실제 번호로 정정됩니다."
                >
                  PO 미발행
                </span>
                <span
                  v-else-if="proj.has_po === false && !proj.completion_exemptions?.PO_ATTACHED"
                  class="ml-1.5 px-1.5 py-0.5 rounded text-4xs font-semibold bg-amber-500/10 text-amber-700 dark:text-amber-300 ring-1 ring-amber-500/25 align-middle whitespace-nowrap inline-block"
                  title="발주 근거 문서(PO·발주서·계약서)가 첨부되지 않았습니다."
                >
                  발주문서 미첨부
                </span>
              </td>
              <td class="px-4 py-2.5 text-slate-700 font-semibold break-keep">{{ proj.name }}</td>
              <td class="px-4 py-2.5 text-slate-500 font-semibold whitespace-nowrap">{{ getCustomerName(proj.customer_id) }}</td>
              <td class="px-4 py-2.5 text-slate-500">
                <div class="font-medium text-slate-700">{{ proj.manager || '-' }}</div>
                <div class="text-3xs font-mono whitespace-nowrap">{{ proj.phone || '-' }}</div>
              </td>
              <td class="px-4 py-2.5 text-slate-500 font-mono whitespace-nowrap">{{ proj.scheduled_date || '-' }}</td>
              <!-- 상태: 클릭해서 바로 변경 -->
              <td class="px-4 py-2.5">
                <button
                  type="button"
                  class="flex items-center gap-1 rounded hover:bg-slate-100 px-1 py-0.5 focus:outline-none focus:ring-1 focus:ring-blue-500 disabled:opacity-50"
                  :disabled="statusSavingId === proj.id"
                  title="클릭해서 진행상태를 변경합니다"
                  @click.stop="toggleStatusMenu(proj, $event)"
                >
                  <AppBadge :status="proj.status" />
                  <svg class="h-3 w-3 text-slate-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7" />
                  </svg>
                </button>
              </td>
              <td class="px-4 py-2.5">
                <div class="flex items-center gap-2 whitespace-nowrap">
                  <AppButton variant="secondary" class="px-2.5 py-1 text-2xs" @click="openEditModal(proj)">수정</AppButton>
                  <AppButton variant="danger-soft" class="px-2.5 py-1 text-2xs" @click="handleDelete(proj.id)">삭제</AppButton>
                </div>
              </td>
            </tr>

            <!-- Expanded Detail Row -->
            <tr v-if="expandedRows.includes(proj.id)">
              <td colspan="8" class="px-6 py-2 bg-slate-50">
                <ProjectItemsPanel :project-id="proj.id" />
              </td>
            </tr>
          </template>
        </tbody>
      </table>
    </div>

    <!-- Pagination -->
    <AppPagination 
      :current-page="page" 
      :total-pages="totalPages" 
      :total-items="totalItems" 
      :limit="limit"
      @page-change="handlePageChange"
      @limit-change="handleLimitChange"
    />

    <!-- 진행상태 변경 메뉴 — 테이블의 가로 스크롤 영역에 잘리지 않도록 fixed 로 띄운다 -->
    <div
      v-if="statusMenuProject"
      class="fixed z-50 w-36 bg-white border border-slate-200 rounded-lg shadow-lg py-1"
      :style="{ top: `${statusMenuPos.top}px`, left: `${statusMenuPos.left}px` }"
      @click.stop
    >
      <button
        v-for="opt in STATUS_OPTIONS"
        :key="opt.value"
        type="button"
        class="w-full flex items-center gap-2 px-3 py-1.5 text-xs font-semibold text-left hover:bg-slate-50"
        :class="statusMenuProject.status === opt.value ? 'text-blue-600' : 'text-slate-600'"
        @click="changeStatus(statusMenuProject, opt.value)"
      >
        <span class="h-1.5 w-1.5 rounded-full shrink-0" :class="opt.dotClass"></span>
        {{ opt.label }}
        <svg v-if="statusMenuProject.status === opt.value" class="h-3.5 w-3.5 ml-auto" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7" />
        </svg>
      </button>
    </div>

    <!-- 완료 처리 체크리스트 -->
    <ProjectCompletionModal
      v-if="isCompletionOpen && completionProject"
      :key="`complete-${completionProject.id}`"
      :is-open="isCompletionOpen"
      :project="completionProject"
      @close="isCompletionOpen = false"
      @completed="fetchProjects"
    />

    <!-- 프로젝트 상세 / 첨부 PO 문서 -->
    <ProjectDetailModal
      v-if="isDetailOpen && detailProjectId !== null"
      :key="detailProjectId"
      :is-open="isDetailOpen"
      :project-id="detailProjectId"
      :customer-name="detailCustomerName"
      @close="isDetailOpen = false"
      @updated="fetchProjects"
    />

    <!-- Create/Edit Modal -->
    <AppModal
      :is-open="isModalOpen" 
      :title="isEditMode ? '프로젝트 정보 수정' : '신규 프로젝트 생성'" 
      size="md" 
      @close="closeModal"
    >
      <form class="space-y-4 font-sans" @submit.prevent="submitForm">
        <!-- PO Number -->
        <div>
          <div class="flex items-center justify-between mb-1">
            <label class="block text-xs font-semibold text-slate-500">PO 번호</label>
            <label v-if="!isEditMode" class="inline-flex items-center gap-1.5 text-xs text-slate-500 cursor-pointer">
              <input
                v-model="form.po_pending"
                type="checkbox"
                class="rounded border-slate-300 text-blue-600 focus:ring-blue-500"
              />
              PO 미발행 (선지원·하도급·구두 발주)
            </label>
          </div>
          <input 
            type="text" 
            :required="!form.po_pending"
            v-model="form.po_number"
            :disabled="isEditMode || form.po_pending"
            :placeholder="form.po_pending ? '내부 관리번호가 자동 발급됩니다 (예: NOPO-261119-01)' : '예: PO381093'"
            class="block w-full px-3 py-2 text-sm border border-slate-300 rounded-md bg-white text-slate-900 focus:outline-none disabled:bg-slate-50 disabled:text-slate-400"
          />
          <p v-if="form.po_pending" class="text-3xs text-slate-400 mt-1">
            나중에 PO를 받아 첨부하면 실제 PO 번호로 자동 정정됩니다.
          </p>
        </div>
        <!-- Name -->
        <div>
          <label class="block text-xs font-semibold text-slate-500 mb-1">프로젝트명</label>
          <input 
            type="text" 
            required 
            v-model="form.name"
            placeholder="예: 대웅제약 ERP 납품 건"
            class="block w-full px-3 py-2 text-sm border border-slate-300 rounded-md bg-white text-slate-900 focus:outline-none"
          />
        </div>
        <!-- Customer Selection -->
        <div>
          <label class="block text-xs font-semibold text-slate-500 mb-1">고객사 선택</label>
          <select
            required
            v-model="form.customer_id"
            class="block w-full px-3 py-2 text-sm border border-slate-300 rounded-md bg-white text-slate-900 focus:outline-none"
            @change="onCustomerChange"
          >
            <option value="" disabled>고객사를 선택하세요</option>
            <option v-for="c in activeCustomers" :key="c.id" :value="c.id">
              {{ c.name }}
            </option>
          </select>
        </div>
        <!-- Contact Info (registered contact picker + editable fields, grouped so the relationship is clear) -->
        <div class="border border-slate-200 rounded-md p-3 bg-slate-50 space-y-3">
          <div class="flex items-center justify-between">
            <label class="text-xs font-semibold text-slate-500">담당자 정보</label>
            <span v-if="selectedContactId" class="text-3xs text-blue-600 font-semibold">
              등록된 담당자 선택됨 — 아래 필드 직접 수정 가능
            </span>
            <span v-else class="text-3xs text-slate-400">직접 입력 중</span>
          </div>

          <div v-if="form.customer_id">
            <select
              v-model="selectedContactId"
              class="block w-full px-3 py-2 text-sm border border-slate-300 rounded-md bg-white text-slate-900 focus:outline-none"
              @change="onContactSelect"
            >
              <option value="">직접 입력</option>
              <option v-if="primaryContactOption" :value="primaryContactOption.id">
                {{ primaryContactOption.name }} ({{ primaryContactOption.phone || '연락처 없음' }}) — 기본 담당자
              </option>
              <option v-for="c in customerContacts" :key="c.id" :value="c.id">
                {{ c.name }} ({{ c.phone || '연락처 없음' }})
              </option>
              <option value="__new__">+ 새 담당자 추가 (고객사 담당자로도 등록)</option>
            </select>
            <p class="text-3xs text-slate-400 mt-1">
              담당자가 퇴사 등으로 바뀌었다면 "+ 새 담당자 추가"로 등록하세요 — 고객사 담당자 목록에도 함께 저장됩니다.
            </p>
          </div>

          <!-- Inline new-contact form -->
          <div v-if="selectedContactId === '__new__'" class="grid grid-cols-3 gap-2 pt-1">
            <input type="text" v-model="newContact.name" placeholder="담당자명" class="px-2.5 py-1.5 text-xs border border-slate-300 rounded-md bg-white" />
            <input type="text" v-model="newContact.phone" placeholder="연락처" class="px-2.5 py-1.5 text-xs border border-slate-300 rounded-md bg-white" />
            <input type="email" v-model="newContact.email" placeholder="이메일" class="px-2.5 py-1.5 text-xs border border-slate-300 rounded-md bg-white" />
            <AppButton variant="secondary" class="col-span-3 py-1 text-2xs" @click="addAndApplyContact">담당자 등록 및 적용</AppButton>
          </div>

          <div class="grid grid-cols-1 gap-2">
            <div>
              <label class="block text-3xs font-semibold text-slate-400 mb-1">납품 담당자명</label>
              <input
                type="text"
                v-model="form.manager"
                placeholder="홍길동"
                class="block w-full px-3 py-2 text-sm border border-slate-300 rounded-md bg-white text-slate-900 focus:outline-none"
                @input="selectedContactId = ''"
              />
            </div>
            <div>
              <label class="block text-3xs font-semibold text-slate-400 mb-1">담당자 연락처</label>
              <input
                type="text"
                v-model="form.phone"
                placeholder="010-1234-5678"
                class="block w-full px-3 py-2 text-sm border border-slate-300 rounded-md bg-white text-slate-900 focus:outline-none"
                @input="selectedContactId = ''"
              />
            </div>
            <div>
              <label class="block text-3xs font-semibold text-slate-400 mb-1">담당자 메일주소</label>
              <input
                type="email"
                v-model="form.email"
                placeholder="example@company.com"
                class="block w-full px-3 py-2 text-sm border border-slate-300 rounded-md bg-white text-slate-900 focus:outline-none"
                @input="selectedContactId = ''"
              />
            </div>
          </div>
        </div>
        <!-- Scheduled Date -->
        <div>
          <label class="block text-xs font-semibold text-slate-500 mb-1">납품 예정일</label>
          <input 
            type="date" 
            v-model="form.scheduled_date"
            class="block w-full px-3 py-2 text-sm border border-slate-300 rounded-md bg-white text-slate-900 focus:outline-none"
          />
        </div>
        <!-- Location -->
        <div>
          <label class="block text-xs font-semibold text-slate-500 mb-1">납품 주소지</label>
          <input 
            type="text" 
            v-model="form.location"
            placeholder="예: 서울특별시 강남구 테헤란로 123"
            class="block w-full px-3 py-2 text-sm border border-slate-300 rounded-md bg-white text-slate-900 focus:outline-none"
          />
        </div>
        <!-- Status -->
        <div>
          <label class="block text-xs font-semibold text-slate-500 mb-1">프로젝트 상태</label>
          <select 
            v-model="form.status"
            class="block w-full px-3 py-2 text-sm border border-slate-300 rounded-md bg-white text-slate-900 focus:outline-none"
          >
            <option value="WAITING">대기 (WAITING)</option>
            <option value="IN_PROGRESS">진행중 (IN_PROGRESS)</option>
            <option value="COMPLETED">완료 (COMPLETED)</option>
          </select>
        </div>
      </form>
      
      <template #footer>
        <AppButton variant="secondary" @click="closeModal">취소</AppButton>
        <AppButton variant="primary" :loading="submitLoading" @click="submitForm">
          {{ isEditMode ? '수정완료' : '등록하기' }}
        </AppButton>
      </template>
    </AppModal>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRoute } from 'vue-router'
import api from '@/utils/api'
import SortTh from '@/components/common/SortTh.vue'
import { nextSort, type SortState } from '@/utils/sort'
import { useUiStore } from '@/stores/ui'
import AppButton from '@/components/common/AppButton.vue'
import AppBadge from '@/components/common/AppBadge.vue'
import AppPagination from '@/components/common/AppPagination.vue'
import AppModal from '@/components/common/AppModal.vue'
import AppSearch from '@/components/common/AppSearch.vue'
import AppTabs from '@/components/common/AppTabs.vue'
import type { TabDefinition } from '@/components/common/AppTabs.vue'
import ProjectItemsPanel from '@/components/domain/ProjectItemsPanel.vue'
import ProjectDetailModal from '@/components/domain/ProjectDetailModal.vue'
import ProjectCompletionModal from '@/components/domain/ProjectCompletionModal.vue'

const route = useRoute()
const uiStore = useUiStore()

const projects = ref<any[]>([])
const activeCustomers = ref<any[]>([])
const loading = ref(false)
const submitLoading = ref(false)

const expandedRows = ref<number[]>([])

// Query filters
const search = ref('')
// 탭 값이 곧 status 쿼리 값 — '' 는 전체
const statusFilter = ref('')

const statusCounts = ref<Record<string, number>>({})

const projectTabs = computed<TabDefinition[]>(() => {
  const c = statusCounts.value
  return [
    { value: 'IN_PROGRESS', label: '진행중', count: c.IN_PROGRESS || 0, dotClass: 'bg-blue-500' },
    { value: 'WAITING', label: '대기', count: c.WAITING || 0, dotClass: 'bg-amber-500' },
    { value: 'COMPLETED', label: '완료', count: c.COMPLETED || 0, dotClass: 'bg-emerald-500' },
    { value: '', label: '전체', count: c.TOTAL || 0 },
  ]
})

// ─── 목록에서 바로 진행상태 변경 ─────────────────────────────────────────
const STATUS_OPTIONS = [
  { value: 'WAITING', label: '대기', dotClass: 'bg-amber-500' },
  { value: 'IN_PROGRESS', label: '진행중', dotClass: 'bg-blue-500' },
  { value: 'COMPLETED', label: '완료', dotClass: 'bg-emerald-500' },
]

const isCompletionOpen = ref(false)
const completionProject = ref<any>(null)

const statusMenuProject = ref<any>(null)
const statusMenuPos = ref({ top: 0, left: 0 })
const statusSavingId = ref<number | null>(null)

function toggleStatusMenu(proj: any, event: MouseEvent) {
  if (statusMenuProject.value?.id === proj.id) {
    closeStatusMenu()
    return
  }
  const rect = (event.currentTarget as HTMLElement).getBoundingClientRect()
  const MENU_HEIGHT = 110
  // 화면 아래쪽 행에서는 버튼 위로 띄운다
  const openUpward = rect.bottom + MENU_HEIGHT > window.innerHeight
  statusMenuPos.value = {
    top: openUpward ? rect.top - MENU_HEIGHT - 4 : rect.bottom + 4,
    left: rect.left,
  }
  statusMenuProject.value = proj
}

function closeStatusMenu() {
  statusMenuProject.value = null
}

async function changeStatus(proj: any, newStatus: string) {
  closeStatusMenu()

  const label = STATUS_OPTIONS.find(o => o.value === newStatus)?.label || newStatus
  const isResync = proj.status === newStatus

  // 완료 처리는 체크리스트 확인을 거친다 (이미 완료된 건의 재동기화는 제외)
  if (newStatus === 'COMPLETED' && !isResync) {
    completionProject.value = proj
    isCompletionOpen.value = true
    return
  }

  // 이미 같은 상태여도 다시 선택할 수 있게 둔다 — 완료 후에 추가된 서버를 맞추는 용도.
  if (isResync && newStatus !== 'COMPLETED' && newStatus !== 'IN_PROGRESS') return

  const message = isResync
    ? `'${proj.name}'은(는) 이미 ${label} 상태입니다.\n소속 서버의 장비상태를 다시 맞출까요? (RMA 제외)`
    : `'${proj.name}'을(를) ${label} 처리하시겠습니까?` +
      (newStatus === 'COMPLETED' ? '\n소속 서버의 장비상태도 납품완료로 함께 변경됩니다. (RMA 제외)' : '')
  if ((newStatus === 'COMPLETED' || isResync) && !confirm(message)) return

  statusSavingId.value = proj.id
  try {
    await api.patch(`/projects/${proj.id}`, { status: newStatus })
    uiStore.addToast(
      isResync ? `소속 서버 장비상태를 다시 맞췄습니다.` : `진행상태를 '${label}'(으)로 변경했습니다.`,
      'success',
    )
    await fetchProjects()
  } catch (error: any) {
    console.error(error)
    uiStore.addToast(error.response?.data?.detail || '진행상태 변경 실패', 'error')
  } finally {
    statusSavingId.value = null
  }
}

// ─── 프로젝트 상세 모달 ──────────────────────────────────────────────────
const isDetailOpen = ref(false)
const detailProjectId = ref<number | null>(null)
const detailCustomerName = ref('')

function isInternalPo(poNumber: string | null | undefined) {
  return /^NOPO-/i.test(poNumber || '')
}

function openDetailModal(proj: any) {
  detailProjectId.value = proj.id
  detailCustomerName.value = getCustomerName(proj.customer_id)
  isDetailOpen.value = true
}

function handleTabChange(tab: string) {
  statusFilter.value = tab
  page.value = 1
  fetchProjects()
}

async function fetchStatusCounts() {
  try {
    const params: any = {}
    if (search.value) params.search = search.value
    if (customerFilter.value) params.customer_id = customerFilter.value
    if (yearFilter.value) params.year = yearFilter.value
    const res = await api.get('/projects/status-counts', { params })
    statusCounts.value = res.data.data || {}
  } catch (error) {
    console.error('프로젝트 상태 건수 조회 실패:', error)
  }
}
const customerFilter = ref('')
// 연도 필터: 기본은 올해. 대시보드 등에서 검색어로 넘어오면 전체 연도에서 찾는다
const yearFilter = ref(String(new Date().getFullYear()))
const yearOptions = ref<number[]>([new Date().getFullYear()])

async function fetchYearOptions() {
  try {
    const res = await api.get('/projects/years')
    yearOptions.value = res.data.data || yearOptions.value
  } catch (error) {
    console.error('프로젝트 연도 목록 조회 실패:', error)
  }
}
const page = ref(1)
const limit = ref(10)
const totalPages = ref(1)
const totalItems = ref(0)

// Modal form state
const isModalOpen = ref(false)
const isEditMode = ref(false)
const currentEditId = ref<number | null>(null)
const form = ref<any>({
  po_number: '',
  po_pending: false,
  name: '',
  customer_id: '',
  manager: '',
  phone: '',
  email: '',
  scheduled_date: '',
  location: '',
  status: 'WAITING'
})

// Registered contacts of the currently selected customer
const customerContacts = ref<any[]>([])
const selectedContactId = ref<number | '' | '__new__' | 'primary'>('')
const newContact = ref({ name: '', phone: '', email: '' })

// 고객사 등록 화면의 "담당자 성함/연락처"(기본 담당자, customer_contacts와 별개인 레거시 필드)를
// 담당자 목록에 자동 포함시켜, 별도로 담당자 관리에 등록하지 않았어도 선택할 수 있게 한다.
const primaryContactOption = computed(() => {
  const customer = activeCustomers.value.find(c => c.id === form.value.customer_id)
  if (!customer?.manager) return null
  const alreadyListed = customerContacts.value.some(c => c.name === customer.manager)
  if (alreadyListed) return null
  return { id: 'primary', name: customer.manager, phone: customer.phone || '' }
})

async function fetchCustomerContacts(customerId: number | string) {
  if (!customerId) {
    customerContacts.value = []
    return
  }
  try {
    const res = await api.get('/contacts', { params: { customer_id: customerId } })
    customerContacts.value = res.data.data
  } catch (error) {
    console.error('담당자 목록 조회 실패:', error)
    customerContacts.value = []
  }
}

function onCustomerChange() {
  selectedContactId.value = ''
  fetchCustomerContacts(form.value.customer_id)
}

function onContactSelect() {
  if (!selectedContactId.value || selectedContactId.value === '__new__') {
    if (selectedContactId.value === '__new__') {
      newContact.value = { name: '', phone: '', email: '' }
    }
    return
  }
  if (selectedContactId.value === 'primary') {
    if (primaryContactOption.value) {
      form.value.manager = primaryContactOption.value.name
      form.value.phone = primaryContactOption.value.phone
      form.value.email = ''
    }
    return
  }
  const contact = customerContacts.value.find(c => c.id === selectedContactId.value)
  if (contact) {
    form.value.manager = contact.name
    form.value.phone = contact.phone || ''
    form.value.email = contact.email || ''
  }
}

async function addAndApplyContact() {
  if (!newContact.value.name.trim()) {
    uiStore.addToast('담당자명을 입력해 주세요.', 'warning')
    return
  }
  if (!form.value.customer_id) return
  try {
    const res = await api.post('/contacts', { customer_id: form.value.customer_id, ...newContact.value })
    const created = res.data.data
    await fetchCustomerContacts(form.value.customer_id)
    selectedContactId.value = created.id
    form.value.manager = created.name
    form.value.phone = created.phone || ''
    form.value.email = created.email || ''
    uiStore.addToast('담당자가 등록되고 적용되었습니다.', 'success')
  } catch (error) {
    console.error(error)
    uiStore.addToast('담당자 등록 실패', 'error')
  }
}

onMounted(() => {
  applyRouteQuery()
  fetchYearOptions()
  fetchProjects()
  fetchActiveCustomers()
  // 상태 변경 메뉴는 바깥을 누르면 닫는다
  document.addEventListener('click', closeStatusMenu)
})

onUnmounted(() => {
  document.removeEventListener('click', closeStatusMenu)
})

// 대시보드 등에서 넘어올 때 URL 쿼리(status/search)를 초기 필터로 반영한다.
function applyRouteQuery() {
  const q = route.query
  if (typeof q.status === 'string' && q.status) statusFilter.value = q.status
  if (typeof q.search === 'string' && q.search) {
    search.value = q.search
    yearFilter.value = ''
  }
  if (typeof q.year === 'string') yearFilter.value = q.year
  // 대시보드 '+ 프로젝트 등록' 버튼으로 들어오면 등록 창을 바로 연다
  if (q.create === '1') setTimeout(openCreateModal, 0)
}

async function fetchProjects() {
  loading.value = true
  try {
    let url = `/projects?page=${page.value}&limit=${limit.value}`
    if (search.value) url += `&search=${encodeURIComponent(search.value)}`
    if (statusFilter.value) url += `&status=${statusFilter.value}`
    if (customerFilter.value) url += `&customer_id=${customerFilter.value}`
    if (yearFilter.value) url += `&year=${yearFilter.value}`
    if (sort.value.key) url += `&sort=${sort.value.key}&order=${sort.value.order}`

    const res = await api.get(url)
    fetchStatusCounts()
    projects.value = res.data.data

    const meta = res.data.meta
    if (meta) {
      totalItems.value = meta.total
      totalPages.value = meta.total_pages
    }
  } catch (error) {
    console.error(error)
    uiStore.addToast('프로젝트 목록 조회 실패', 'error')
  } finally {
    loading.value = false
  }
}

async function fetchActiveCustomers() {
  try {
    const res = await api.get('/customers?limit=100&status=ACTIVE')
    activeCustomers.value = res.data.data
  } catch (error) {
    console.error('Active customers fetch failed:', error)
  }
}

function getCustomerName(customerId: number) {
  const c = activeCustomers.value.find(item => item.id === customerId)
  return c ? c.name : `고객사(ID:${customerId})`
}

function toggleRow(id: number) {
  if (expandedRows.value.includes(id)) {
    expandedRows.value = expandedRows.value.filter(rId => rId !== id)
  } else {
    expandedRows.value.push(id)
  }
}

function handleSearch(val: string) {
  search.value = val
  page.value = 1
  fetchProjects()
}

function handlePageChange(newPage: number) {
  page.value = newPage
  fetchProjects()
}

function handleLimitChange(newLimit: number) {
  limit.value = newLimit
  page.value = 1
  fetchProjects()
}

function openCreateModal() {
  isEditMode.value = false
  currentEditId.value = null
  form.value = {
    po_number: '',
    po_pending: false,
    name: '',
    customer_id: '',
    manager: '',
    phone: '',
    email: '',
    scheduled_date: '',
    location: '',
    status: 'WAITING'
  }
  customerContacts.value = []
  selectedContactId.value = ''
  isModalOpen.value = true
}

function openEditModal(item: any) {
  isEditMode.value = true
  currentEditId.value = item.id
  form.value = {
    po_number: item.po_number,
    name: item.name,
    customer_id: item.customer_id,
    manager: item.manager || '',
    phone: item.phone || '',
    email: item.email || '',
    scheduled_date: item.scheduled_date || '',
    location: item.location || '',
    status: item.status
  }
  selectedContactId.value = ''
  fetchCustomerContacts(item.customer_id)
  isModalOpen.value = true
}

function closeModal() {
  isModalOpen.value = false
}

async function submitForm() {
  if (!form.value.customer_id) {
    uiStore.addToast('고객사를 선택해 주세요.', 'warning')
    return
  }
  submitLoading.value = true
  try {
    const payload = { ...form.value }
    if (!payload.scheduled_date) delete payload.scheduled_date
    if (isEditMode.value) {
      delete payload.po_pending
    } else if (payload.po_pending) {
      // PO 미발행이면 번호는 서버가 발급한다
      delete payload.po_number
    }

    if (isEditMode.value && currentEditId.value) {
      await api.patch(`/projects/${currentEditId.value}`, payload)
      uiStore.addToast('프로젝트 정보가 수정되었습니다.', 'success')
    } else {
      await api.post('/projects', payload)
      uiStore.addToast('새 프로젝트가 등록되었습니다.', 'success')
    }
    closeModal()
    fetchProjects()
  } catch (error: any) {
    console.error(error)
    const errDetail = error.response?.data?.detail || '요청 처리 실패'
    uiStore.addToast(errDetail, 'error')
  } finally {
    submitLoading.value = false
  }
}

async function handleDelete(id: number) {
  if (!confirm('정말로 이 프로젝트를 삭제하시겠습니까? (Soft Delete)')) return
  try {
    await api.delete(`/projects/${id}`)
    uiStore.addToast('프로젝트가 안전하게 삭제되었습니다.', 'success')
    fetchProjects()
  } catch (error) {
    console.error(error)
    uiStore.addToast('프로젝트 삭제 실패', 'error')
  }
}

// ─── 열 정렬 (서버에서 정렬, 머리글을 누를 때마다 오름/내림 전환) ───
const sort = ref<SortState>({ key: null, order: 'asc' })
function onSort(field: string) {
  sort.value = nextSort(sort.value, field)
  page.value = 1
  fetchProjects()
}
</script>
