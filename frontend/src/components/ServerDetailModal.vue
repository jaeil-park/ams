<template>
  <!-- 서버 상세: AMS 에 등록된 스펙 + 소속 프로젝트·고객사·납품지 + 워런티 + Dell 출고 구성 -->
  <AppModal :is-open="serverId !== null" :title="title" size="xl" @close="emit('close')">
    <div v-if="loading" class="py-14 text-center text-ink-4 text-sm">불러오는 중...</div>
    <div v-else-if="loadError" class="py-14 text-center text-rose-500 text-sm">{{ loadError }}</div>

    <div v-else-if="data" class="space-y-4 text-[15.5px]">
      <!-- 요약 줄 -->
      <div class="flex flex-wrap items-center gap-2">
        <span class="font-mono text-base font-bold text-ink">{{ s.serial_tag }}</span>
        <span class="text-ink-3">{{ s.model }}</span>
        <AppBadge :status="s.status" />
        <span v-if="data.warranty" class="px-2 py-0.5 rounded text-3xs font-bold"
              :class="inWarranty ? 'bg-emerald-100 text-emerald-700' : 'bg-rose-100 text-rose-700'">
          {{ inWarranty ? 'Warranty-In' : 'Warranty-Out' }}
        </span>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
        <!-- 프로젝트 -->
        <section class="panel !p-4">
          <h4 class="panel-title mb-2">프로젝트</h4>
          <template v-if="data.project">
            <dl class="kv">
              <dt>PO</dt>
              <dd>
                <a class="text-brand font-mono font-semibold hover:underline cursor-pointer" @click="goProject">
                  {{ data.project.po_number || '-' }}
                </a>
              </dd>
              <dt>프로젝트명</dt><dd class="font-semibold">{{ data.project.name }}</dd>
              <dt>고객사</dt><dd>{{ data.customer?.name || '-' }}</dd>
              <dt>담당자</dt><dd>{{ data.project.manager || '-' }} <span class="text-ink-4 font-mono">{{ data.project.phone || '' }}</span></dd>
              <dt>납품일정</dt><dd class="font-mono">{{ data.project.scheduled_date || '-' }}</dd>
              <dt>진행상태</dt><dd><AppBadge :status="data.project.status" /></dd>
            </dl>
          </template>
          <p v-else class="text-ink-4">연결된 프로젝트가 없습니다.</p>
        </section>

        <!-- 납품·워런티 -->
        <section class="panel !p-4">
          <h4 class="panel-title mb-2">납품 · 워런티</h4>
          <dl class="kv">
            <dt>납품완료일</dt><dd class="font-mono">{{ s.in_date || '-' }}</dd>
            <dt>납품지</dt>
            <dd>{{ data.address ? `${data.address.location} · ${data.address.address}` : (data.project?.location || '-') }}</dd>
            <template v-if="data.warranty">
              <dt>워런티</dt>
              <dd class="font-mono">{{ data.warranty.start_date }} ~ {{ data.warranty.end_date }}
                <span class="text-ink-4">({{ remainText }})</span></dd>
              <dt>지원 등급</dt><dd>{{ data.warranty.service_level || '-' }}</dd>
              <dt>출고일</dt><dd class="font-mono">{{ (data.warranty.ship_date || '').slice(0, 10) || '-' }}</dd>
              <dt>출처</dt><dd class="text-ink-3">{{ data.warranty.source }}</dd>
            </template>
            <template v-else>
              <dt>워런티</dt><dd class="text-ink-4">조회 기록 없음 (워런티 조회 메뉴에서 조회하면 반영됩니다)</dd>
            </template>
          </dl>
        </section>
      </div>

      <!-- AMS 등록 스펙 -->
      <section class="panel !p-4">
        <h4 class="panel-title mb-2">AMS 등록 스펙</h4>
        <div v-if="!hasSpec" class="text-ink-4">등록된 스펙 정보가 없습니다. 납품목록(서버)에서 수정할 수 있습니다.</div>
        <dl v-else class="kv kv-wide">
          <template v-if="s.cpu_model || s.cpu_core">
            <dt>CPU</dt><dd>{{ s.cpu_model || '-' }}<span v-if="s.cpu_core" class="text-ink-4"> · {{ s.cpu_core }} Core</span></dd>
          </template>
          <template v-if="s.mem_capacity || s.mem_gen">
            <dt>메모리</dt>
            <dd>{{ s.mem_capacity ? `${s.mem_capacity}GB` : '-' }}<span class="text-ink-4">{{ s.mem_gen ? ` · ${s.mem_gen}` : '' }}{{ s.mem_qty ? ` · ${s.mem_qty}EA` : '' }}</span></dd>
          </template>
          <template v-for="d in disks" :key="d.n">
            <dt>디스크 {{ d.n }}</dt>
            <dd>{{ d.spec }}<span class="text-ink-4">{{ d.qty ? ` × ${d.qty}` : '' }}{{ d.raid ? ` · ${d.raid}` : '' }}</span></dd>
          </template>
          <template v-if="s.nic1 || s.nic2">
            <dt>NIC</dt><dd>{{ [s.nic1, s.nic2].filter(Boolean).join(' / ') }}</dd>
          </template>
          <template v-for="(p, i) in (s.extra_parts || [])" :key="'x' + i">
            <dt>{{ p.name || '추가 부품' }}</dt><dd>{{ p.spec || '-' }}<span class="text-ink-4">{{ p.qty ? ` × ${p.qty}` : '' }}</span></dd>
          </template>
          <template v-if="s.host_name || s.service_ip || s.mgmt_ip">
            <dt>호스트 / IP</dt>
            <dd class="font-mono">{{ s.host_name || '-' }} <span class="text-ink-4">{{ s.service_ip || '' }}{{ s.mgmt_ip ? ` · iDRAC ${s.mgmt_ip}` : '' }}</span></dd>
          </template>
          <template v-if="s.bios_ver || s.idrac_ver || s.raid_ver">
            <dt>펌웨어</dt>
            <dd class="font-mono text-ink-3">BIOS {{ s.bios_ver || '-' }} · iDRAC {{ s.idrac_ver || '-' }} · RAID {{ s.raid_ver || '-' }}</dd>
          </template>
          <template v-if="s.notes"><dt>메모</dt><dd class="whitespace-pre-line">{{ s.notes }}</dd></template>
        </dl>
      </section>

      <!-- Dell 출고 구성 -->
      <section v-if="data.is_dell" class="panel !p-4">
        <div class="flex items-center justify-between mb-2">
          <h4 class="panel-title">Dell 출고 구성 <span class="panel-sub">TechDirect API</span></h4>
          <span v-if="dell && !dell.error" class="text-2xs text-ink-4">
            {{ dell.system_description || '' }}{{ dell.ship_date ? ` · 출고 ${String(dell.ship_date).slice(0, 10)}` : '' }}
          </span>
        </div>
        <div v-if="dellLoading" class="text-ink-4 py-3">Dell 에서 구성 정보를 불러오는 중...</div>
        <div v-else-if="dell?.error" class="text-amber-600 py-2">{{ dell.error }}</div>
        <div v-else-if="dell && !dell.components?.length" class="text-ink-4 py-2">구성품 정보가 없습니다.</div>
        <div v-else-if="dell" class="max-h-72 overflow-y-auto border border-line rounded">
          <table class="min-w-full text-xs">
            <thead class="bg-surface-2 sticky top-0">
              <tr class="text-left text-ink-3">
                <th class="px-3 py-2 whitespace-nowrap">구성 항목</th>
                <th class="px-3 py-2 whitespace-nowrap">파트넘버</th>
                <th class="px-3 py-2 whitespace-nowrap">파트 설명</th>
                <th class="px-3 py-2 text-right whitespace-nowrap">수량</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-line">
              <tr v-for="(c, i) in dell.components" :key="i">
                <td class="px-3 py-1.5">{{ c.item_description || c.item_number || '-' }}</td>
                <td class="px-3 py-1.5 font-mono whitespace-nowrap">{{ c.part_number || '-' }}</td>
                <td class="px-3 py-1.5 text-ink-3">{{ c.part_description || '-' }}</td>
                <td class="px-3 py-1.5 text-right tabular-nums">{{ c.qty ?? '-' }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
    </div>
  </AppModal>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import api from '@/utils/api'
import AppModal from '@/components/common/AppModal.vue'
import AppBadge from '@/components/common/AppBadge.vue'

const props = defineProps<{ serverId: number | null }>()
const emit = defineEmits<{ (e: 'close'): void }>()
const router = useRouter()

const loading = ref(false)
const loadError = ref('')
const data = ref<any>(null)
const dell = ref<any>(null)
const dellLoading = ref(false)

const s = computed(() => data.value?.server ?? {})
const title = computed(() => (data.value ? `서버 상세 · ${s.value.serial_tag}` : '서버 상세'))

const disks = computed(() =>
  [1, 2, 3, 4, 5]
    .map((n) => ({ n, spec: String(s.value[`disk${n}_spec`] ?? '').replace(/^[\s,]+|[\s,]+$/g, ''), qty: s.value[`disk${n}_qty`], raid: s.value[`disk${n}_raid`] }))
    .filter((d) => d.spec))

const hasSpec = computed(() => {
  const v = s.value
  return Boolean(v.cpu_model || v.cpu_core || v.mem_capacity || v.mem_gen || disks.value.length || v.nic1 || v.nic2 ||
    v.extra_parts?.length || v.host_name || v.service_ip || v.mgmt_ip || v.bios_ver || v.idrac_ver || v.raid_ver || v.notes)
})

const daysLeft = computed(() => {
  const end = data.value?.warranty?.end_date
  if (!end) return null
  return Math.ceil((new Date(end + 'T23:59:59').getTime() - Date.now()) / 86400000)
})
const inWarranty = computed(() => (daysLeft.value ?? -1) >= 0)
const remainText = computed(() => {
  const d = daysLeft.value
  if (d === null) return ''
  return d >= 0 ? `잔여 ${d}일` : `만료 ${-d}일 경과`
})

async function load(id: number) {
  loading.value = true
  loadError.value = ''
  data.value = null
  dell.value = null
  try {
    const res = await api.get(`/inventory/${id}/overview`)
    data.value = res.data.data
    if (data.value.is_dell) loadDell(id)
  } catch (e: any) {
    loadError.value = e?.response?.data?.detail || '서버 정보를 불러오지 못했습니다.'
  } finally {
    loading.value = false
  }
}

async function loadDell(id: number) {
  dellLoading.value = true
  try {
    const res = await api.get(`/inventory/${id}/dell-config`)
    if (props.serverId === id) dell.value = res.data.data
  } catch {
    if (props.serverId === id) dell.value = { error: 'Dell 구성 정보를 불러오지 못했습니다.' }
  } finally {
    dellLoading.value = false
  }
}

function goProject() {
  const po = data.value?.project?.po_number
  emit('close')
  router.push({ path: '/projects', query: po ? { search: po } : {} })
}

watch(() => props.serverId, (id) => { if (id !== null) load(id) }, { immediate: true })
</script>

<style scoped>
.kv { display: grid; grid-template-columns: 6.5rem 1fr; row-gap: .4rem; column-gap: .75rem; }
.kv-wide { grid-template-columns: 7rem 1fr; }
.kv dt { color: rgb(var(--c-ink-4)); font-size: 14.5px; }
.kv dd { color: rgb(var(--c-ink-2)); min-width: 0; overflow-wrap: anywhere; }
</style>
