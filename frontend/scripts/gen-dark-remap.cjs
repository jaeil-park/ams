/**
 * 다크 테마 색 보정 CSS 생성기
 *
 * 기존 화면들은 라이트 기준 Tailwind 색 클래스(bg-white, text-slate-700, bg-emerald-50 …)를 직접 쓴다.
 * 화면을 하나하나 고치지 않고도 다크 테마에서 읽히도록, html.dark 아래에서 그 클래스들을
 * 디자인 토큰(--c-*) 또는 반투명 색으로 다시 칠하는 CSS 를 만든다.
 *
 * 실행: node scripts/gen-dark-remap.cjs > src/assets/styles/theme-dark-remap.css
 */
const colors = require('tailwindcss/colors')

const hexToRgb = (h) => {
  const n = parseInt(h.slice(1), 16)
  return `${(n >> 16) & 255} ${(n >> 8) & 255} ${n & 255}`
}
const esc = (cls) => cls.replace(/:/g, '\\:').replace(/\//g, '\\/')
const out = []
const rule = (cls, decl, pseudo = '') => out.push(`html.dark .${esc(cls)}${pseudo}{${decl}}`)

// ─── 무채색 (slate / gray) → 토큰 ──────────────────────────────────────────
for (const g of ['slate', 'gray']) {
  rule(`bg-${g}-50`, 'background-color:rgb(var(--c-surface-2))')
  rule(`bg-${g}-100`, 'background-color:rgb(var(--c-surface-3))')
  rule(`bg-${g}-200`, 'background-color:rgb(var(--c-surface-3))')
  for (const s of [900, 800]) rule(`text-${g}-${s}`, 'color:rgb(var(--c-ink))')
  for (const s of [700, 600]) rule(`text-${g}-${s}`, 'color:rgb(var(--c-ink-2))')
  rule(`text-${g}-500`, 'color:rgb(var(--c-ink-3))')
  rule(`text-${g}-400`, 'color:rgb(var(--c-ink-4))')
  for (const s of [100, 200]) {
    rule(`border-${g}-${s}`, 'border-color:rgb(var(--c-line))')
    out.push(`html.dark .divide-${g}-${s}>:not([hidden])~:not([hidden]){border-color:rgb(var(--c-line))}`)
  }
  rule(`border-${g}-300`, 'border-color:rgb(var(--c-line-2))')
  rule(`ring-${g}-300`, '--tw-ring-color:rgb(var(--c-line-2))')
  for (const s of [50, 100]) rule(`hover:bg-${g}-${s}`, 'background-color:rgb(var(--c-hover))', ':hover')
  rule(`hover:bg-${g}-200`, 'background-color:rgb(var(--c-surface-3))', ':hover')
  for (const s of [600, 700, 800]) rule(`hover:text-${g}-${s}`, 'color:rgb(var(--c-ink))', ':hover')
  rule(`disabled:bg-${g}-50`, 'background-color:rgb(var(--c-surface-3))', ':disabled')
  rule(`disabled:text-${g}-400`, 'color:rgb(var(--c-ink-4))', ':disabled')
  rule(`disabled:text-${g}-500`, 'color:rgb(var(--c-ink-4))', ':disabled')
  rule(`placeholder-${g}-400`, 'color:rgb(var(--c-ink-4))', '::placeholder')
}
rule('bg-white', 'background-color:rgb(var(--c-surface))')
rule('focus-within:bg-white', 'background-color:rgb(var(--c-surface))', ':focus-within')
rule('hover:bg-white', 'background-color:rgb(var(--c-surface-2))', ':hover')

// ─── 유채색: 옅은 배경 → 반투명, 진한 글자 → 밝은 글자, 옅은 테두리 → 반투명 ──────
const hues = ['blue', 'emerald', 'rose', 'red', 'amber', 'green', 'indigo', 'violet', 'teal', 'cyan',
  'orange', 'sky', 'yellow', 'purple', 'lime', 'pink', 'fuchsia']
for (const h of hues) {
  const p = colors[h]
  const base = hexToRgb(p[500])
  rule(`bg-${h}-50`, `background-color:rgb(${base} / .10)`)
  rule(`bg-${h}-100`, `background-color:rgb(${base} / .16)`)
  rule(`bg-${h}-200`, `background-color:rgb(${base} / .24)`)
  rule(`hover:bg-${h}-50`, `background-color:rgb(${base} / .14)`, ':hover')
  rule(`hover:bg-${h}-100`, `background-color:rgb(${base} / .22)`, ':hover')
  for (const s of [700, 800, 900]) rule(`text-${h}-${s}`, `color:${p[300]}`)
  for (const s of [500, 600]) rule(`text-${h}-${s}`, `color:${p[400]}`)
  for (const s of [600, 700, 800]) rule(`hover:text-${h}-${s}`, `color:${p[300]}`, ':hover')
  for (const s of [100, 200, 300]) rule(`border-${h}-${s}`, `border-color:rgb(${base} / .35)`)
}

console.log('/* 자동 생성 파일 — scripts/gen-dark-remap.cjs 로 다시 만든다. 직접 고치지 말 것 */')
console.log(out.join('\n'))
