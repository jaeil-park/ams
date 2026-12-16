<template>
  <div class="space-y-6 font-sans">
    <!-- Header Page Banner -->
    <div class="flex items-center justify-between select-none">
      <div>
        <h1 class="text-xl font-bold text-slate-800">납품목록 (서버 재고)</h1>
        <p class="text-xs text-slate-400 mt-1">서버 인벤토리 단건 및 동일 사양 대량 입고 제어</p>
      </div>
      <div class="flex gap-2">
        <AppButton variant="secondary" class="text-xs" @click="openBulkModal">
          <svg class="h-4 w-4 mr-1" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 7v8a2 2 0 002 2h6M8 7V5a2 2 0 012-2h4.586a1 1 0 01.707.293l4.414 4.414a1 1 0 01.293.707V15a2 2 0 01-2 2h-2M8 7H6a2 2 0 00-2 2v10a2 2 0 002 2h8a2 2 0 002-2v-2" />
          </svg>
          동일사양 다건 복사 입고
        </AppButton>
        <AppButton variant="primary" class="text-xs" @click="openCreateModal">
          <svg class="h-4 w-4 mr-1" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4" />
          </svg>
          서버 단건 입고 등록
        </AppButton>
      </div>
    </div>

    <!-- 입고 / 출고 탭 -->
    <div class="bg-white rounded-lg border border-slate-200 shadow-sm">
      <AppTabs v-model="activeTab" :tabs="inventoryTabs" @update:model-value="handleTabChange" />

      <!-- Search / Filter bar -->
      <div class="p-4 flex flex-col sm:flex-row items-center justify-between gap-4 select-none">
        <div class="w-full sm:max-w-xs">
          <AppSearch v-model="search" placeholder="시리얼 태그(S/N) 또는 모델 검색..." @search="handleSearch" />
        </div>

        <div class="flex items-center gap-4">
          <!-- PO/프로젝트별 그룹 보기 -->
          <label class="flex items-center gap-1.5 text-xs font-semibold text-slate-500 cursor-pointer">
            <input type="checkbox" v-model="groupByProject" class="rounded border-slate-300 text-blue-600 focus:ring-blue-500" />
            PO/프로젝트별 묶어보기
          </label>

          <!-- 입고 탭 안에서의 세부 상태 필터 -->
          <div v-if="activeTab === 'INBOUND'" class="flex items-center gap-2">
            <span class="text-xs text-slate-400 font-semibold">세부 상태:</span>
            <select
              v-model="statusFilter"
              class="text-xs font-semibold bg-white border border-slate-300 rounded px-2.5 py-1.5 focus:outline-none focus:ring-1 focus:ring-blue-500"
              @change="handleSearch(search)"
            >
              <option value="">입고 전체</option>
              <option value="IN_STOCK">재고 (IN_STOCK)</option>
              <option value="RESERVED">예약 (RESERVED)</option>
              <option value="SCHEDULED">납품예정 (SCHEDULED)</option>
            </select>
          </div>
        </div>
      </div>
    </div>

    <!-- Grouped view: PO/프로젝트 단위로 묶어서 표시 (현재 페이지 기준) -->
    <div v-if="groupByProject" class="space-y-3">
      <p class="text-3xs text-slate-400 select-none">
        현재 페이지에 조회된 {{ servers.length }}대를 PO/프로젝트 단위로 묶어 표시합니다.
        전체를 한 번에 묶어 보려면 아래 '표시 건수'를 늘려주세요.
      </p>
      <div v-if="!loading && servers.length === 0" class="bg-white border border-dashed border-slate-200 rounded-lg py-10 text-center text-xs text-slate-400">
        조회된 서버가 없습니다.
      </div>
      <div
        v-for="group in groupedServers"
        :key="group.key"
        class="bg-white rounded-lg border border-slate-200 shadow-sm overflow-hidden"
      >
        <button
          type="button"
          class="w-full flex items-center justify-between px-4 py-3 bg-slate-50 hover:bg-slate-100 transition-colors text-left"
          @click="toggleGroup(group.key)"
        >
          <div class="flex items-center gap-2 min-w-0">
            <svg
              class="h-4 w-4 text-slate-400 transition-transform shrink-0"
              :class="collapsedGroups.has(group.key) ? '' : 'rotate-90'"
              fill="none" viewBox="0 0 24 24" stroke="currentColor"
            >
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
            </svg>
            <span class="font-mono text-xs font-bold text-blue-600 shrink-0">{{ group.poNumber }}</span>
            <span class="text-xs font-semibold text-slate-700 truncate">{{ group.projectName }}</span>
          </div>
          <span class="text-xs font-bold text-slate-500 shrink-0 ml-3">{{ group.items.length }} 대</span>
        </button>
        <div v-show="!collapsedGroups.has(group.key)" class="divide-y divide-slate-100">
          <div
            v-for="item in group.items"
            :key="item.id"
            class="flex items-center gap-3 px-4 py-2.5 text-xs hover:bg-slate-50"
          >
            <span class="text-slate-400 font-mono w-24 shrink-0">{{ item.in_date || '-' }}</span>
            <span
              class="font-mono font-bold text-blue-600 cursor-pointer hover:underline w-32 shrink-0"
              @click="viewDetails(item.id)"
            >
              {{ item.serial_tag }}
            </span>
            <span class="text-slate-600 font-medium flex-1 truncate">{{ item.model }}</span>
            <AppBadge :status="item.status" />
            <div class="flex items-center gap-2 shrink-0">
              <AppButton variant="secondary" class="px-2.5 py-1 text-2xs" @click="openEditModal(item)">수정</AppButton>
              <AppButton variant="danger-soft" class="px-2.5 py-1 text-2xs" @click="handleDelete(item.id)">삭제</AppButton>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Master Table -->
    <AppTable
      v-else
      :columns="columns"
      :items="servers"
      :loading="loading"
      @sort="handleSort"
    >
      <template #serial_tag="{ item }">
        <span 
          class="font-mono font-bold text-blue-600 cursor-pointer hover:underline"
          @click="viewDetails(item.id)"
        >
          {{ item.serial_tag }}
        </span>
      </template>
      <template #status="{ item }">
        <AppBadge :status="item.status" />
      </template>
      <template #project_id="{ item }">
        <span class="text-xs text-slate-500 font-medium">
          {{ getProjectName(item.project_id) }}
        </span>
      </template>
      <template #actions="{ item }">
        <div class="flex items-center gap-2">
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

    <!-- 1. Create/Edit Single Modal -->
    <AppModal 
      :is-open="isModalOpen" 
      :title="isEditMode ? '서버 정보 수정' : '단건 입고 등록'" 
      size="lg" 
      @close="closeModal"
    >
      <form class="space-y-4 text-xs font-sans" @submit.prevent="submitForm">
        <!-- Basic info row -->
        <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label class="block font-semibold text-slate-500 mb-1">시리얼 태그 (S/N) *</label>
            <input 
              type="text" 
              required 
              v-model="form.serial_tag"
              :disabled="isEditMode"
              placeholder="예: 7XYZ123"
              class="block w-full px-3 py-2 border border-slate-300 rounded-md focus:outline-none focus:ring-1 focus:ring-blue-500"
            />
          </div>
          <div>
            <label class="block font-semibold text-slate-500 mb-1">장비 모델명 *</label>
            <input 
              type="text" 
              required 
              v-model="form.model"
              placeholder="예: PowerEdge R760"
              class="block w-full px-3 py-2 border border-slate-300 rounded-md focus:outline-none"
            />
          </div>
          <div>
            <label class="block font-semibold text-slate-500 mb-1">제조사 (Vendor)</label>
            <input 
              type="text" 
              v-model="form.vendor"
              placeholder="예: DELL"
              class="block w-full px-3 py-2 border border-slate-300 rounded-md focus:outline-none"
            />
          </div>
          <div>
            <label class="block font-semibold text-slate-500 mb-1">입고 날짜</label>
            <input 
              type="date" 
              v-model="form.in_date"
              class="block w-full px-3 py-2 border border-slate-300 rounded-md focus:outline-none"
            />
          </div>
        </div>

        <h4 class="font-bold text-slate-800 pb-1 border-b border-slate-100 pt-3">하드웨어 상세 사양</h4>
        <div class="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-4">
          <div>
            <label class="block font-semibold text-slate-500 mb-1">CPU 모델</label>
            <input type="text" v-model="form.cpu_model" placeholder="Xeon Gold 6430" class="block w-full px-3 py-2 border border-slate-300 rounded-md" />
          </div>
          <div>
            <label class="block font-semibold text-slate-500 mb-1">CPU 코어 수</label>
            <input type="number" v-model="form.cpu_core" class="block w-full px-3 py-2 border border-slate-300 rounded-md" />
          </div>
          <div>
            <label class="block font-semibold text-slate-500 mb-1">MEM 총 용량 (GB)</label>
            <input type="number" v-model="form.mem_capacity" class="block w-full px-3 py-2 border border-slate-300 rounded-md" />
          </div>
          <div>
            <label class="block font-semibold text-slate-500 mb-1">MEM 규격</label>
            <input type="text" v-model="form.mem_gen" placeholder="DDR5 ECC" class="block w-full px-3 py-2 border border-slate-300 rounded-md" />
          </div>
          <div>
            <label class="block font-semibold text-slate-500 mb-1">MEM 장착 개수</label>
            <input type="number" v-model="form.mem_qty" class="block w-full px-3 py-2 border border-slate-300 rounded-md" />
          </div>
        </div>

        <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label class="block font-semibold text-slate-500 mb-1">DISK 1 사양</label>
            <input type="text" v-model="form.disk1_spec" placeholder="1.92TB SATA SSD" class="block w-full px-3 py-2 border border-slate-300 rounded-md" />
          </div>
          <div>
            <label class="block font-semibold text-slate-500 mb-1">DISK 1 수량 & RAID</label>
            <div class="flex gap-2">
              <input type="number" v-model="form.disk1_qty" placeholder="개수" class="block w-1/3 px-3 py-2 border border-slate-300 rounded-md" />
              <input type="text" v-model="form.disk1_raid" placeholder="RAID 1" class="block w-2/3 px-3 py-2 border border-slate-300 rounded-md" />
            </div>
          </div>
        </div>

        <div v-for="n in extraDiskSlots" :key="n" class="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label class="block font-semibold text-slate-500 mb-1">DISK {{ n }} 사양</label>
            <input type="text" v-model="form[`disk${n}_spec`]" placeholder="3.84TB NVMe SSD" class="block w-full px-3 py-2 border border-slate-300 rounded-md" />
          </div>
          <div>
            <label class="block font-semibold text-slate-500 mb-1">DISK {{ n }} 수량 & RAID</label>
            <div class="flex gap-2">
              <input type="number" v-model="form[`disk${n}_qty`]" placeholder="개수" class="block w-1/3 px-3 py-2 border border-slate-300 rounded-md" />
              <input type="text" v-model="form[`disk${n}_raid`]" placeholder="RAID 1" class="block w-2/3 px-3 py-2 border border-slate-300 rounded-md" />
            </div>
          </div>
        </div>
        <button
          v-if="diskCount < 5"
          type="button"
          class="text-blue-600 font-semibold hover:underline"
          @click="diskCount++"
        >
          + 디스크 사양 추가 ({{ diskCount }}/5)
        </button>

        <h4 class="font-bold text-slate-800 pb-1 border-b border-slate-100 pt-3">추가 파트 (NIC, HBA, GPU 등)</h4>
        <div v-for="(part, idx) in form.extra_parts" :key="idx" class="flex gap-2 items-center">
          <input type="text" v-model="part.name" placeholder="부품명 (예: NIC)" class="block w-1/3 px-3 py-2 border border-slate-300 rounded-md" />
          <input type="text" v-model="part.spec" placeholder="사양" class="block w-1/3 px-3 py-2 border border-slate-300 rounded-md" />
          <input type="number" v-model="part.qty" placeholder="수량" class="block w-1/6 px-3 py-2 border border-slate-300 rounded-md" />
          <button type="button" class="text-slate-400 hover:text-red-600 shrink-0" title="삭제" @click="form.extra_parts.splice(idx, 1)">
            <svg class="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" /></svg>
          </button>
        </div>
        <button type="button" class="text-blue-600 font-semibold hover:underline" @click="form.extra_parts.push({ name: '', spec: '', qty: 1 })">
          + 파트 추가
        </button>

        <div>
          <label class="block font-semibold text-slate-500 mb-1">비고</label>
          <textarea
            v-model="form.notes"
            rows="2"
            placeholder="특이사항을 입력하세요"
            class="block w-full px-3 py-2 border border-slate-300 rounded-md"
          ></textarea>
        </div>

        <h4 class="font-bold text-slate-800 pb-1 border-b border-slate-100 pt-3">소속 프로젝트 및 네트워크 정보</h4>
        <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label class="block font-semibold text-slate-500 mb-1">프로젝트 할당</label>
            <select 
              v-model="form.project_id"
              class="block w-full px-3 py-2 border border-slate-300 rounded-md bg-white text-slate-900 focus:outline-none"
            >
              <option :value="null">미할당 (재고 상태)</option>
              <option v-for="p in activeProjects" :key="p.id" :value="p.id">
                {{ p.name }} ({{ p.po_number }})
              </option>
            </select>
          </div>
          <div>
            <label class="block font-semibold text-slate-500 mb-1">장비 상태</label>
            <select 
              v-model="form.status"
              class="block w-full px-3 py-2 border border-slate-300 rounded-md bg-white text-slate-900 focus:outline-none"
            >
              <option value="IN_STOCK">재고 (IN_STOCK)</option>
              <option value="RESERVED">예약 (RESERVED)</option>
              <option value="SCHEDULED">납품예정 (SCHEDULED)</option>
              <option value="DELIVERED">납품완료 (DELIVERED)</option>
              <option value="RMA">RMA</option>
            </select>
          </div>
        </div>
      </form>
      
      <template #footer>
        <AppButton variant="secondary" @click="closeModal">취소</AppButton>
        <AppButton variant="primary" :loading="submitLoading" @click="submitForm">
          {{ isEditMode ? '수정완료' : '등록하기' }}
        </AppButton>
      </template>
    </AppModal>

    <!-- 2. Create Bulk Copy Modal -->
    <AppModal 
      :is-open="isBulkModalOpen" 
      title="동일사양 대량 복사 입고" 
      size="lg" 
      @close="closeBulkModal"
    >
      <div class="space-y-4 text-xs font-sans">
        <!-- Serial Tags Textarea -->
        <div>
          <label class="block font-bold text-slate-700 mb-1">시리얼 태그 리스트 *</label>
          <textarea 
            required 
            v-model="bulkSerialsText"
            rows="4"
            placeholder="시리얼 번호들을 엔터(줄바꿈) 또는 쉼표(,)로 분리해서 입력해 주세요. 입력한 개수만큼 장비 자산이 개별 등록됩니다."
            class="block w-full px-3 py-2 border border-slate-300 rounded-md focus:outline-none focus:ring-1 focus:ring-blue-500 font-mono text-xs"
          ></textarea>
          <label class="mt-2 flex items-center gap-2 text-slate-600">
            <input v-model="bulkLookupWarranty" type="checkbox" class="rounded border-slate-300" />
            입고 후 Dell·HPE 제조사 워런티 자동 조회 (조회되면 서버 워런티에 자동 저장)
          </label>
        </div>

        <h4 class="font-bold text-slate-800 pb-1 border-b border-slate-100 pt-3">기본 입고 장비 공동 사양</h4>
        <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label class="block font-semibold text-slate-500 mb-1">공동 모델명 *</label>
            <input type="text" required v-model="bulkForm.model" placeholder="PowerEdge R760" class="block w-full px-3 py-2 border border-slate-300 rounded-md" />
          </div>
          <div>
            <label class="block font-semibold text-slate-500 mb-1">제조사 (Vendor)</label>
            <input type="text" v-model="bulkForm.vendor" placeholder="DELL" class="block w-full px-3 py-2 border border-slate-300 rounded-md" />
          </div>
        </div>

        <h4 class="font-bold text-slate-800 pb-1 border-b border-slate-100 pt-3">하드웨어 상세 사양</h4>
        <div class="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-4">
          <div>
            <label class="block font-semibold text-slate-500 mb-1">CPU 모델</label>
            <input type="text" v-model="bulkForm.cpu_model" placeholder="Xeon Gold 6430" class="block w-full px-3 py-2 border border-slate-300 rounded-md" />
          </div>
          <div>
            <label class="block font-semibold text-slate-500 mb-1">CPU 코어 수</label>
            <input type="number" v-model="bulkForm.cpu_core" class="block w-full px-3 py-2 border border-slate-300 rounded-md" />
          </div>
          <div>
            <label class="block font-semibold text-slate-500 mb-1">MEM 총 용량 (GB)</label>
            <input type="number" v-model="bulkForm.mem_capacity" class="block w-full px-3 py-2 border border-slate-300 rounded-md" />
          </div>
          <div>
            <label class="block font-semibold text-slate-500 mb-1">MEM 규격</label>
            <input type="text" v-model="bulkForm.mem_gen" placeholder="DDR5 ECC" class="block w-full px-3 py-2 border border-slate-300 rounded-md" />
          </div>
          <div>
            <label class="block font-semibold text-slate-500 mb-1">MEM 장착 개수</label>
            <input type="number" v-model="bulkForm.mem_qty" class="block w-full px-3 py-2 border border-slate-300 rounded-md" />
          </div>
        </div>

        <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label class="block font-semibold text-slate-500 mb-1">DISK 1 사양</label>
            <input type="text" v-model="bulkForm.disk1_spec" placeholder="1.92TB SATA SSD" class="block w-full px-3 py-2 border border-slate-300 rounded-md" />
          </div>
          <div>
            <label class="block font-semibold text-slate-500 mb-1">DISK 1 수량 & RAID</label>
            <div class="flex gap-2">
              <input type="number" v-model="bulkForm.disk1_qty" placeholder="개수" class="block w-1/3 px-3 py-2 border border-slate-300 rounded-md" />
              <input type="text" v-model="bulkForm.disk1_raid" placeholder="RAID 1" class="block w-2/3 px-3 py-2 border border-slate-300 rounded-md" />
            </div>
          </div>
        </div>

        <div v-for="n in extraBulkDiskSlots" :key="n" class="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label class="block font-semibold text-slate-500 mb-1">DISK {{ n }} 사양</label>
            <input type="text" v-model="bulkForm[`disk${n}_spec`]" placeholder="3.84TB NVMe SSD" class="block w-full px-3 py-2 border border-slate-300 rounded-md" />
          </div>
          <div>
            <label class="block font-semibold text-slate-500 mb-1">DISK {{ n }} 수량 & RAID</label>
            <div class="flex gap-2">
              <input type="number" v-model="bulkForm[`disk${n}_qty`]" placeholder="개수" class="block w-1/3 px-3 py-2 border border-slate-300 rounded-md" />
              <input type="text" v-model="bulkForm[`disk${n}_raid`]" placeholder="RAID 1" class="block w-2/3 px-3 py-2 border border-slate-300 rounded-md" />
            </div>
          </div>
        </div>
        <button
          v-if="bulkDiskCount < 5"
          type="button"
          class="text-blue-600 font-semibold hover:underline"
          @click="bulkDiskCount++"
        >
          + 디스크 사양 추가 ({{ bulkDiskCount }}/5)
        </button>

        <h4 class="font-bold text-slate-800 pb-1 border-b border-slate-100 pt-3">추가 파트 (NIC, HBA, GPU 등)</h4>
        <div v-for="(part, idx) in bulkForm.extra_parts" :key="idx" class="flex gap-2 items-center">
          <input type="text" v-model="part.name" placeholder="부품명 (예: NIC)" class="block w-1/3 px-3 py-2 border border-slate-300 rounded-md" />
          <input type="text" v-model="part.spec" placeholder="사양" class="block w-1/3 px-3 py-2 border border-slate-300 rounded-md" />
          <input type="number" v-model="part.qty" placeholder="수량" class="block w-1/6 px-3 py-2 border border-slate-300 rounded-md" />
          <button type="button" class="text-slate-400 hover:text-red-600 shrink-0" title="삭제" @click="bulkForm.extra_parts.splice(idx, 1)">
            <svg class="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" /></svg>
          </button>
        </div>
        <button type="button" class="text-blue-600 font-semibold hover:underline" @click="bulkForm.extra_parts.push({ name: '', spec: '', qty: 1 })">
          + 파트 추가
        </button>

        <div>
          <label class="block font-semibold text-slate-500 mb-1">비고</label>
          <textarea
            v-model="bulkForm.notes"
            rows="2"
            placeholder="특이사항을 입력하세요 (전체 대수 공통 적용)"
            class="block w-full px-3 py-2 border border-slate-300 rounded-md"
          ></textarea>
        </div>
      </div>

      <template #footer>
        <AppButton variant="secondary" @click="closeBulkModal">취소</AppButton>
        <AppButton variant="primary" :loading="submitLoading" @click="submitBulkForm">
          대량 복사 등록 실행
        </AppButton>
      </template>
    </AppModal>

    <!-- 3. Server Detail Modal -->
    <ServerDetailModal 
      v-if="isDetailOpen && currentServerId" 
      :is-open="isDetailOpen" 
      :server-id="currentServerId" 
      @close="closeDetails"
      @updated="fetchInventory"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import api from '@/utils/api'
import { useUiStore } from '@/stores/ui'
import AppButton from '@/components/common/AppButton.vue'
import AppBadge from '@/components/common/AppBadge.vue'
import AppTable from '@/components/common/AppTable.vue'
import type { ColumnDefinition } from '@/components/common/AppTable.vue'
import AppSearch from '@/components/common/AppSearch.vue'
import AppPagination from '@/components/common/AppPagination.vue'
import AppModal from '@/components/common/AppModal.vue'
import AppTabs from '@/components/common/AppTabs.vue'
import type { TabDefinition } from '@/components/common/AppTabs.vue'
import ServerDetailModal from '@/components/domain/ServerDetailModal.vue'

const route = useRoute()
const uiStore = useUiStore()

const servers = ref<any[]>([])
const activeProjects = ref<any[]>([])
const loading = ref(false)
const submitLoading = ref(false)

// Query filters
const search = ref('')
const statusFilter = ref('')

// ─── 입고 / 출고 탭 ──────────────────────────────────────────────────────
// 입고 = 아직 고객사로 나가지 않은 장비(재고/예약/납품예정)
// 출고 = 납품이 끝난 장비(납품완료). RMA는 별도 트랙이라 탭을 나눈다.
const INBOUND_STATUSES = ['IN_STOCK', 'RESERVED', 'SCHEDULED']
const activeTab = ref<'ALL' | 'INBOUND' | 'OUTBOUND' | 'RMA' | string>('INBOUND')
const statusCounts = ref<Record<string, number>>({})

const inventoryTabs = computed<TabDefinition[]>(() => {
  const c = statusCounts.value
  const inbound = INBOUND_STATUSES.reduce((sum, s) => sum + (c[s] || 0), 0)
  return [
    { value: 'INBOUND', label: '입고 (재고)', count: inbound, dotClass: 'bg-emerald-500' },
    { value: 'OUTBOUND', label: '출고 (납품완료)', count: c.DELIVERED || 0, dotClass: 'bg-blue-500' },
    { value: 'RMA', label: 'RMA', count: c.RMA || 0, dotClass: 'bg-rose-500' },
    { value: 'ALL', label: '전체', count: c.TOTAL || 0 },
  ]
})

/** 현재 탭 + 세부 상태 필터를 API의 status 쿼리 값으로 변환 */
function currentStatusParam(): string {
  if (activeTab.value === 'OUTBOUND') return 'DELIVERED'
  if (activeTab.value === 'RMA') return 'RMA'
  if (activeTab.value === 'INBOUND') {
    return statusFilter.value || INBOUND_STATUSES.join(',')
  }
  return ''
}

function handleTabChange(tab: string) {
  activeTab.value = tab
  // 입고 탭을 벗어나면 세부 상태 필터는 의미가 없으므로 초기화
  if (tab !== 'INBOUND') statusFilter.value = ''
  page.value = 1
  fetchInventory()
}

async function fetchStatusCounts() {
  try {
    const params: any = {}
    if (search.value) params.search = search.value
    const res = await api.get('/inventory/status-counts', { params })
    statusCounts.value = res.data.data || {}
  } catch (error) {
    console.error('장비상태 건수 조회 실패:', error)
  }
}
const page = ref(1)
const limit = ref(10)
const totalPages = ref(1)
const totalItems = ref(0)
const sortField = ref('created_at')
const sortOrder = ref('desc')

const columns: ColumnDefinition[] = [
  { key: 'in_date', label: '입고일자', sortable: true },
  { key: 'serial_tag', label: '시리얼태그(S/N)', sortable: true },
  { key: 'model', label: '장비 모델', sortable: true },
  { key: 'status', label: '상태', sortable: true },
  { key: 'project_id', label: '소속 프로젝트', sortable: true },
  { key: 'actions', label: '관리' }
]

// Modal Form State (Single)
const isModalOpen = ref(false)
const isEditMode = ref(false)
const currentEditId = ref<number | null>(null)
const diskCount = ref(1)
const extraDiskSlots = computed(() => {
  const slots = []
  for (let n = 2; n <= diskCount.value; n++) slots.push(n)
  return slots
})

function emptyDiskFields() {
  const fields: any = {}
  for (let n = 1; n <= 5; n++) {
    fields[`disk${n}_spec`] = ''
    fields[`disk${n}_qty`] = null
    fields[`disk${n}_raid`] = ''
  }
  return fields
}

// item에 채워진 disk 슬롯 중 가장 큰 번호를 반환 (최소 1)
function highestFilledDiskSlot(item: any) {
  let max = 1
  for (let n = 2; n <= 5; n++) {
    if (item[`disk${n}_spec`] || item[`disk${n}_qty`] || item[`disk${n}_raid`]) max = n
  }
  return max
}

const form = ref<any>({
  serial_tag: '',
  model: '',
  vendor: 'DELL',
  in_date: '',
  status: 'IN_STOCK',
  project_id: null,
  cpu_model: '',
  cpu_core: null,
  mem_capacity: null,
  mem_gen: 'DDR5 ECC',
  mem_qty: null,
  ...emptyDiskFields(),
  extra_parts: [] as any[],
  notes: ''
})

// Modal Form State (Bulk)
const isBulkModalOpen = ref(false)
const bulkDiskCount = ref(1)
const extraBulkDiskSlots = computed(() => {
  const slots = []
  for (let n = 2; n <= bulkDiskCount.value; n++) slots.push(n)
  return slots
})
const bulkSerialsText = ref('')
const bulkLookupWarranty = ref(true)
const bulkForm = ref<any>({
  model: '',
  vendor: 'DELL',
  status: 'IN_STOCK',
  project_id: null,
  cpu_model: '',
  cpu_core: null,
  mem_capacity: null,
  mem_gen: 'DDR5 ECC',
  mem_qty: null,
  ...emptyDiskFields(),
  extra_parts: [] as any[],
  notes: ''
})

// Detail modal state
const isDetailOpen = ref(false)
const currentServerId = ref<number | null>(null)

onMounted(() => {
  applyRouteQuery()
  fetchInventory()
  fetchActiveProjects()
})

// 대시보드 등에서 넘어올 때 URL 쿼리(status/search)를 초기 탭·필터로 반영한다.
function applyRouteQuery() {
  const q = route.query
  if (typeof q.search === 'string' && q.search) search.value = q.search
  if (typeof q.status === 'string' && q.status) {
    if (q.status === 'DELIVERED') {
      activeTab.value = 'OUTBOUND'
    } else if (q.status === 'RMA') {
      activeTab.value = 'RMA'
    } else if (INBOUND_STATUSES.includes(q.status)) {
      activeTab.value = 'INBOUND'
      statusFilter.value = q.status
    }
  }
}

async function fetchInventory() {
  loading.value = true
  try {
    let url = `/inventory?page=${page.value}&limit=${limit.value}`
    if (search.value) url += `&search=${encodeURIComponent(search.value)}`
    const statusParam = currentStatusParam()
    if (statusParam) url += `&status=${statusParam}`
    if (sortField.value) url += `&sort=${sortField.value}&order=${sortOrder.value}`

    const res = await api.get(url)
    fetchStatusCounts()
    servers.value = res.data.data

    const meta = res.data.meta
    if (meta) {
      totalItems.value = meta.total
      totalPages.value = meta.total_pages
    }
  } catch (error) {
    console.error(error)
    uiStore.addToast('서버 재고 목록 조회 실패', 'error')
  } finally {
    loading.value = false
  }
}

async function fetchActiveProjects() {
  try {
    const res = await api.get('/projects?limit=100')
    activeProjects.value = res.data.data
  } catch (error) {
    console.error('Active projects list failed:', error)
  }
}

// ─── PO/프로젝트별 그룹 보기 ─────────────────────────────────────────────
// 서버는 S/N·워런티·IP가 장비마다 다르므로 행 자체는 1대 = 1행을 유지하고,
// 보기 방식만 PO 단위로 접어서 묶는다.
const groupByProject = ref(false)
const collapsedGroups = ref<Set<string>>(new Set())

const groupedServers = computed(() => {
  const map = new Map<string, { key: string; poNumber: string; projectName: string; items: any[] }>()
  for (const s of servers.value) {
    const key = String(s.project_id ?? 'none')
    if (!map.has(key)) {
      const proj = s.project_id ? activeProjects.value.find(p => p.id === s.project_id) : null
      map.set(key, {
        key,
        poNumber: proj?.po_number || (s.project_id ? `ID:${s.project_id}` : '미할당'),
        projectName: getProjectName(s.project_id),
        items: [],
      })
    }
    map.get(key)!.items.push(s)
  }
  // 대수가 많은 그룹부터, 미할당은 항상 맨 뒤
  return [...map.values()].sort((a, b) => {
    if (a.key === 'none') return 1
    if (b.key === 'none') return -1
    return b.items.length - a.items.length
  })
})

function toggleGroup(key: string) {
  const next = new Set(collapsedGroups.value)
  next.has(key) ? next.delete(key) : next.add(key)
  collapsedGroups.value = next
}

function getProjectName(projId: number | null) {
  if (!projId) return '미할당 (가용재고)'
  const p = activeProjects.value.find(item => item.id === projId)
  return p ? p.name : `프로젝트(ID:${projId})`
}

function handleSearch(val: string) {
  search.value = val
  page.value = 1
  fetchInventory()
}

function handlePageChange(newPage: number) {
  page.value = newPage
  fetchInventory()
}

function handleLimitChange(newLimit: number) {
  limit.value = newLimit
  page.value = 1
  fetchInventory()
}

function handleSort(payload: { key: string; order: 'asc' | 'desc' }) {
  sortField.value = payload.key
  sortOrder.value = payload.order
  fetchInventory()
}

// Single edit workflow
function openCreateModal() {
  isEditMode.value = false
  currentEditId.value = null
  diskCount.value = 1
  form.value = {
    serial_tag: '',
    model: '',
    vendor: 'DELL',
    in_date: new Date().toISOString().substring(0, 10),
    status: 'IN_STOCK',
    project_id: null,
    cpu_model: '',
    cpu_core: null,
    mem_capacity: null,
    mem_gen: 'DDR5 ECC',
    mem_qty: null,
    ...emptyDiskFields(),
    extra_parts: [],
    notes: ''
  }
  isModalOpen.value = true
}

function openEditModal(item: any) {
  isEditMode.value = true
  currentEditId.value = item.id
  const diskFields: any = {}
  for (let n = 1; n <= 5; n++) {
    diskFields[`disk${n}_spec`] = item[`disk${n}_spec`] || ''
    diskFields[`disk${n}_qty`] = item[`disk${n}_qty`] || null
    diskFields[`disk${n}_raid`] = item[`disk${n}_raid`] || ''
  }
  form.value = {
    serial_tag: item.serial_tag,
    model: item.model,
    vendor: item.vendor || 'DELL',
    in_date: item.in_date || '',
    status: item.status,
    project_id: item.project_id,
    cpu_model: item.cpu_model || '',
    cpu_core: item.cpu_core || null,
    mem_capacity: item.mem_capacity || null,
    mem_gen: item.mem_gen || 'DDR5 ECC',
    mem_qty: item.mem_qty || null,
    ...diskFields,
    extra_parts: item.extra_parts ? item.extra_parts.map((p: any) => ({ ...p })) : [],
    notes: item.notes || ''
  }
  diskCount.value = highestFilledDiskSlot(item)
  isModalOpen.value = true
}

function closeModal() {
  isModalOpen.value = false
}

async function submitForm() {
  submitLoading.value = true
  try {
    const payload = { ...form.value }
    if (isEditMode.value && currentEditId.value) {
      await api.patch(`/inventory/${currentEditId.value}`, payload)
      uiStore.addToast('서버 자산 정보가 수정되었습니다.', 'success')
    } else {
      await api.post('/inventory', payload)
      uiStore.addToast('신규 서버 장비가 안전하게 입고되었습니다.', 'success')
    }
    closeModal()
    fetchInventory()
  } catch (error: any) {
    console.error(error)
    const errDetail = error.response?.data?.detail || '입고 처리 실패'
    uiStore.addToast(errDetail, 'error')
  } finally {
    submitLoading.value = false
  }
}

// Bulk edit workflow
function openBulkModal() {
  bulkSerialsText.value = ''
  bulkDiskCount.value = 1
  bulkForm.value = {
    model: '',
    vendor: 'DELL',
    status: 'IN_STOCK',
    project_id: null,
    cpu_model: '',
    cpu_core: null,
    mem_capacity: null,
    mem_gen: 'DDR5 ECC',
    mem_qty: null,
    ...emptyDiskFields(),
    extra_parts: [],
    notes: ''
  }
  isBulkModalOpen.value = true
}

function closeBulkModal() {
  isBulkModalOpen.value = false
}

async function submitBulkForm() {
  if (!bulkSerialsText.value.trim()) {
    uiStore.addToast('하나 이상의 Serial Tag를 입력해 주세요.', 'warning')
    return
  }
  
  // Parse serial list
  const tags = bulkSerialsText.value
    .split(/[\n,]/)
    .map(t => t.trim())
    .filter(t => t.length > 0)

  if (tags.length === 0) {
    uiStore.addToast('유효한 시리얼 태그 리스트를 찾을 수 없습니다.', 'warning')
    return
  }

  submitLoading.value = true
  try {
    const payload = {
      serial_tags: tags,
      base_info: {
        serial_tag: 'BULK_TEMP_VAL', // backend validator bypass
        ...bulkForm.value
      }
    }

    const bulkRes = await api.post('/inventory/bulk', payload)
    uiStore.addToast(`성공적으로 ${tags.length}대의 서버 장비 입고 완료!`, 'success')
    if (bulkLookupWarranty.value) {
      const ids = (bulkRes.data?.data ?? []).map((s: { id: number }) => s.id)
      if (ids.length) {
        api.post('/warranty-lookups/inventory', { inventory_ids: ids, apply_to_inventory: true })
          .then(() => uiStore.addToast(`${ids.length}대 워런티 자동 조회를 요청했습니다. 진행 상황은 '워런티 조회' 메뉴에서 확인하세요.`, 'success'))
          .catch(() => uiStore.addToast('워런티 자동 조회 요청에 실패했습니다.', 'warning'))
      }
    }
    closeBulkModal()
    fetchInventory()
  } catch (error: any) {
    console.error(error)
    const errDetail = error.response?.data?.detail || '대량 입고 처리 실패'
    uiStore.addToast(errDetail, 'error')
  } finally {
    submitLoading.value = false
  }
}

// Detail workflow
function viewDetails(id: number) {
  currentServerId.value = id
  isDetailOpen.value = true
}

function closeDetails() {
  isDetailOpen.value = false
  currentServerId.value = null
}

async function handleDelete(id: number) {
  if (!confirm('정말로 이 서버 자산을 삭제하시겠습니까? (Soft Delete)')) return
  try {
    await api.delete(`/inventory/${id}`)
    uiStore.addToast('자산이 성공적으로 삭제(Soft Delete) 처리되었습니다.', 'success')
    fetchInventory()
  } catch (error) {
    console.error(error)
    uiStore.addToast('자산 삭제 처리 실패', 'error')
  }
}
</script>
