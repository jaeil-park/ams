// 목록 열 정렬 공통 유틸 (화면에서 정렬하는 목록용)
export type SortOrder = 'asc' | 'desc'
export interface SortState { key: string | null; order: SortOrder }

// 서버(DB) 정렬과 같은 순서: 숫자, 영문, 한글(가나다) 순
const collator = new Intl.Collator('en', { numeric: true, sensitivity: 'base' })

function normalize(v: unknown): unknown {
  if (v === undefined || v === '' ) return null
  return v
}

/** 빈 값은 방향과 관계없이 항상 맨 뒤. 숫자는 숫자로, 글자는 한글·숫자 자연 순서로 비교한다. */
export function compareValues(a: unknown, b: unknown, order: SortOrder): number {
  const x = normalize(a)
  const y = normalize(b)
  if (x === null || x === undefined) return y === null || y === undefined ? 0 : 1
  if (y === null || y === undefined) return -1
  let r: number
  if (typeof x === 'number' && typeof y === 'number') r = x - y
  else if (typeof x === 'boolean' && typeof y === 'boolean') r = Number(x) - Number(y)
  else r = collator.compare(String(x), String(y))
  return order === 'desc' ? -r : r
}

export function sortRows<T>(rows: T[], key: string | null, order: SortOrder,
                            accessor?: (row: T, key: string) => unknown): T[] {
  if (!key) return rows
  const get = accessor ?? ((row: T, k: string) => (row as Record<string, unknown>)[k])
  // 같은 값은 원래 순서를 유지 (Array.prototype.sort 는 안정 정렬)
  return [...rows].sort((a, b) => compareValues(get(a, key), get(b, key), order))
}

/** 같은 열을 다시 누르면 방향 전환, 다른 열이면 오름차순부터 */
export function nextSort(cur: SortState, key: string): SortState {
  if (cur.key === key) return { key, order: cur.order === 'asc' ? 'desc' : 'asc' }
  return { key, order: 'asc' }
}

/** 서버 정렬용 쿼리 파라미터 */
export function sortParams(s: SortState): Record<string, string> {
  return s.key ? { sort: s.key, order: s.order } : {}
}
