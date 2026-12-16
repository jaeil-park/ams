<template>
  <div class="space-y-6 font-sans">
    <!-- Header Page Banner -->
    <div class="flex items-center justify-between select-none">
      <div>
        <h1 class="text-xl font-bold text-slate-800">납품이력</h1>
        <p class="text-xs text-slate-400 mt-1">납품 완료 장비 히스토리 · 시리얼, 모델명, 상태를 누르면 프로젝트·워런티·스펙 상세를 볼 수 있습니다</p>
      </div>
    </div>

    <!-- Stats summary box -->
    <div class="grid grid-cols-1 sm:grid-cols-3 gap-4 select-none">
      <div class="bg-white p-4 rounded-lg border border-slate-200 shadow-sm">
        <span class="block text-4xs font-bold text-slate-400 uppercase tracking-wider">납품완료 장비</span>
        <h3 class="text-xl font-black text-slate-800 mt-1">{{ totalDelivered }} 대</h3>
      </div>
    </div>

    <!-- Main Data Table -->
    <AppTable :columns="columns" :items="deliveredServers" :loading="loading" local-sort>
      <template #serial_tag="{ item }">
        <button type="button" class="font-mono font-semibold text-brand hover:underline" title="서버 상세 보기"
                @click="detailId = item.id">{{ item.serial_tag }}</button>
      </template>
      <template #model="{ item }">
        <button type="button" class="text-ink-2 hover:text-brand hover:underline" title="서버 상세 보기"
                @click="detailId = item.id">{{ item.model }}</button>
      </template>
      <template #status="{ item }">
        <button type="button" title="서버 상세 보기" @click="detailId = item.id">
          <AppBadge :status="item.status" />
        </button>
      </template>
    </AppTable>

    <!-- 시리얼·모델·상태를 누르면 프로젝트, 워런티, 스펙, Dell 출고 구성을 한 번에 보여 준다 -->
    <ServerDetailModal :server-id="detailId" @close="detailId = null" />
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import api from '@/utils/api'
import AppBadge from '@/components/common/AppBadge.vue'
import AppTable from '@/components/common/AppTable.vue'
import type { ColumnDefinition } from '@/components/common/AppTable.vue'
import ServerDetailModal from '@/components/ServerDetailModal.vue'

const detailId = ref<number | null>(null)

const deliveredServers = ref<any[]>([])
const totalDelivered = ref(0)
const loading = ref(false)

const columns: ColumnDefinition[] = [
  { key: 'in_date', label: '납품완료날짜', sortable: true },
  { key: 'serial_tag', label: '시리얼태그(S/N)', sortable: true },
  { key: 'model', label: '모델명', sortable: true },
  { key: 'status', label: '상태', sortable: true }
]

onMounted(() => {
  fetchDeliveredItems()
})

async function fetchDeliveredItems() {
  loading.value = true
  try {
    // 상태 필터는 서버에서 건다 — 가져온 뒤 브라우저에서 걸러내면
    // 장비가 limit을 넘어섰을 때 오래된 납품 건이 조용히 누락된다.
    const res = await api.get('/inventory', { params: { status: 'DELIVERED', limit: 1000 } })
    deliveredServers.value = res.data.data
    totalDelivered.value = res.data.meta?.total ?? res.data.data.length
  } catch (error) {
    console.error('Delivered items fetch failed:', error)
  } finally {
    loading.value = false
  }
}
</script>
