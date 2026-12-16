<template>
  <div class="panel overflow-x-auto !p-0">
    <table class="min-w-full text-[13px]">
      <thead class="bg-surface-2/80 border-b border-line">
        <tr>
          <th
            v-for="col in columns"
            :key="col.key"
            :class="[
              'px-4 py-3 text-left text-[11.5px] font-bold text-ink-3 uppercase tracking-wider whitespace-nowrap',
              col.key === 'actions' ? 'sticky-actions bg-surface-2' : '',
              col.sortable ? 'cursor-pointer hover:text-ink select-none' : '',
              sortKey === col.key ? 'text-brand' : ''
            ]"
            @click="col.sortable && handleSort(col.key)"
          >
            <div class="flex items-center gap-1">
              <span>{{ col.label }}</span>
              <span v-if="col.sortable" class="text-ink-4">
                <svg v-if="sortKey !== col.key" class="h-3 w-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 16V4m0 0L3 8m4-4l4 4m6 0v12m0 0l4-4m-4 4l-4-4" />
                </svg>
                <svg v-else-if="sortOrder === 'asc'" class="h-3 w-3 text-brand" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 10l7-7m0 0l7 7m-7-7v18" />
                </svg>
                <svg v-else class="h-3 w-3 text-brand" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 14l-7 7m0 0l-7-7m7 7V3" />
                </svg>
              </span>
            </div>
          </th>
        </tr>
      </thead>
      
      <tbody class="divide-y divide-line">
        <!-- Loading Skeleton -->
        <template v-if="loading">
          <tr v-for="n in 5" :key="n">
            <td v-for="col in columns" :key="col.key" class="px-4 py-2.5 whitespace-nowrap">
              <div class="h-4 bg-surface-3 rounded animate-pulse w-2/3"></div>
            </td>
          </tr>
        </template>
        
        <!-- Empty State -->
        <tr v-else-if="rows.length === 0">
          <td :colspan="columns.length" class="px-6 py-14 text-center text-ink-4">
            <svg class="mx-auto h-8 w-8 text-ink-4/60 mb-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M20 13V6a2 2 0 00-2-2H6a2 2 0 00-2 2v7m16 0a2 2 0 01-2 2H6a2 2 0 01-2-2m16 0l-3.5 3.5a2 2 0 01-2.8 0L9 14" />
            </svg>
            조회된 데이터가 없습니다.
          </td>
        </tr>

        <!-- Data Rows -->
        <tr 
          v-else 
          v-for="(item, idx) in rows" 
          :key="item.id || idx"
          class="hover:bg-hover/70 transition-colors"
        >
          <td
            v-for="col in columns"
            :key="col.key"
            :class="['px-4 py-2.5 whitespace-nowrap text-ink-2', col.key === 'actions' ? 'sticky-actions bg-surface' : '']"
          >
            <slot :name="col.key" :item="item" :index="idx">
              {{ item[col.key] }}
            </slot>
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import { sortRows } from '@/utils/sort'

export interface ColumnDefinition {
  key: string
  label: string
  sortable?: boolean
  /** localSort 일 때 정렬에 쓸 값 (화면에 보이는 이름 등). 없으면 item[key] */
  sortValue?: (item: any) => unknown
}

interface Props {
  columns: ColumnDefinition[]
  items: any[]
  loading?: boolean
  /** true 면 받은 items 를 화면에서 정렬한다 (페이지 없이 전부 불러오는 목록용) */
  localSort?: boolean
}

const props = withDefaults(defineProps<Props>(), {
  loading: false,
  localSort: false
})

const emit = defineEmits<{
  (e: 'sort', payload: { key: string; order: 'asc' | 'desc' }): void
}>()

const sortKey = ref<string | null>(null)
const sortOrder = ref<'asc' | 'desc'>('asc')

function handleSort(key: string) {
  if (sortKey.value === key) {
    sortOrder.value = sortOrder.value === 'asc' ? 'desc' : 'asc'
  } else {
    sortKey.value = key
    sortOrder.value = 'asc'
  }
  emit('sort', { key, order: sortOrder.value })
}

const rows = computed(() => {
  if (!props.localSort || !sortKey.value) return props.items
  const col = props.columns.find(c => c.key === sortKey.value)
  return sortRows(props.items, sortKey.value, sortOrder.value,
    col?.sortValue ? (row) => col.sortValue!(row) : undefined)
})
</script>

<style scoped>
/* 관리(버튼) 열은 표가 옆으로 넘쳐도 오른쪽에 고정해서 항상 보이게 한다 */
.sticky-actions {
  position: sticky;
  right: 0;
  z-index: 1;
  box-shadow: -10px 0 12px -10px rgb(0 0 0 / .25);
}
</style>
