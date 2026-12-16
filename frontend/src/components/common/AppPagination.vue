<template>
  <div class="panel flex items-center justify-between px-4 py-2.5 sm:px-5 mt-3">
    <div class="flex flex-1 justify-between sm:hidden">
      <AppButton
        variant="secondary"
        :disabled="currentPage <= 1"
        @click="changePage(currentPage - 1)"
      >
        이전
      </AppButton>
      <AppButton
        variant="secondary"
        :disabled="currentPage >= totalPages"
        @click="changePage(currentPage + 1)"
      >
        다음
      </AppButton>
    </div>
    
    <div class="hidden sm:flex sm:flex-1 sm:items-center sm:justify-between">
      <div class="flex items-center gap-3">
        <p class="text-xs text-ink-3">
          총 <span class="font-semibold text-ink num">{{ totalItems }}</span>개 중
          <span class="font-semibold text-ink num">{{ startRange }}</span> -
          <span class="font-semibold text-ink num">{{ endRange }}</span> 표시
        </p>
        <!-- 페이지당 표시 건수 -->
        <div class="flex items-center gap-1.5">
          <label class="text-xs text-ink-4 font-semibold select-none">표시 건수:</label>
          <select
            :value="limit"
            class="text-xs font-semibold bg-surface-2 text-ink border border-line-2 rounded-md px-2 py-1 focus:outline-none focus:ring-1 focus:ring-brand/40"
            @change="changeLimit($event)"
          >
            <option v-for="opt in pageSizeOptions" :key="opt.value" :value="opt.value">
              {{ opt.label }}
            </option>
          </select>
        </div>
      </div>
      <div>
        <nav class="isolate inline-flex gap-1" aria-label="Pagination">
          <!-- Previous Button -->
          <button
            :disabled="currentPage <= 1"
            class="relative inline-flex items-center rounded-md px-2 py-1.5 text-ink-3 ring-1 ring-inset ring-line hover:bg-hover focus:z-20 focus:outline-offset-0 disabled:opacity-50 disabled:cursor-not-allowed"
            @click="changePage(currentPage - 1)"
          >
            <span class="sr-only">Previous</span>
            <svg class="h-4 w-4" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true">
              <path fill-rule="evenodd" d="M12.79 5.23a.75.75 0 01-.02 1.06L8.83 10l3.94 3.71a.75.75 0 11-1.04 1.08l-4.5-4.25a.75.75 0 010-1.08l4.5-4.25a.75.75 0 011.06.02z" clip-rule="evenodd" />
            </svg>
          </button>

          <!-- Pages -->
          <button
            v-for="page in visiblePages"
            :key="page"
            :aria-current="currentPage === page ? 'page' : undefined"
            :class="[
              currentPage === page 
                ? 'relative z-10 inline-flex items-center rounded-md bg-brand/15 px-3 py-1.5 text-xs font-bold text-brand ring-1 ring-inset ring-brand/40 num'
                : 'relative inline-flex items-center rounded-md px-3 py-1.5 text-xs font-semibold text-ink-2 ring-1 ring-inset ring-line hover:bg-hover num'
            ]"
            @click="changePage(page)"
          >
            {{ page }}
          </button>

          <!-- Next Button -->
          <button
            :disabled="currentPage >= totalPages"
            class="relative inline-flex items-center rounded-md px-2 py-1.5 text-ink-3 ring-1 ring-inset ring-line hover:bg-hover focus:z-20 focus:outline-offset-0 disabled:opacity-50 disabled:cursor-not-allowed"
            @click="changePage(currentPage + 1)"
          >
            <span class="sr-only">Next</span>
            <svg class="h-4 w-4" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true">
              <path fill-rule="evenodd" d="M7.21 14.77a.75.75 0 01.02-1.06L11.17 10 7.23 6.29a.75.75 0 111.04-1.08l4.5 4.25a.75.75 0 010 1.08l-4.5 4.25a.75.75 0 01-1.06-.02z" clip-rule="evenodd" />
            </svg>
          </button>
        </nav>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import AppButton from '@/components/common/AppButton.vue'

interface Props {
  currentPage: number
  totalPages: number
  totalItems: number
  limit: number
  /** 페이지당 표시 건수 선택지 (미지정 시 기본값 사용) */
  pageSizes?: number[]
}

const props = withDefaults(defineProps<Props>(), {
  pageSizes: () => [10, 30, 50, 100, 1000],
})
const emit = defineEmits<{
  (e: 'page-change', page: number): void
  (e: 'limit-change', limit: number): void
}>()

// 1000건은 사실상 '전체'로 취급 (백엔드 limit 상한과 동일)
const pageSizeOptions = computed(() =>
  props.pageSizes.map(v => ({ value: v, label: v >= 1000 ? '전체' : `${v}개` })),
)

function changeLimit(e: Event) {
  const next = Number((e.target as HTMLSelectElement).value)
  if (next && next !== props.limit) emit('limit-change', next)
}

const startRange = computed(() => (props.currentPage - 1) * props.limit + 1)
const endRange = computed(() => Math.min(props.currentPage * props.limit, props.totalItems))

const visiblePages = computed(() => {
  const pages: number[] = []
  const maxVisible = 5
  let start = Math.max(1, props.currentPage - Math.floor(maxVisible / 2))
  let end = Math.min(props.totalPages, start + maxVisible - 1)

  if (end - start + 1 < maxVisible) {
    start = Math.max(1, end - maxVisible + 1)
  }

  for (let i = start; i <= end; i++) {
    pages.push(i)
  }
  return pages
})

function changePage(page: number) {
  if (page >= 1 && page <= props.totalPages) {
    emit('page-change', page)
  }
}
</script>
