/**
 * stores/theme.ts — 다크/라이트 테마
 * - 기본은 다크. 사용자가 바꾸면 브라우저(localStorage)에 기억한다.
 * - html 요소에 dark 클래스를 붙였다 뗀다 (index.html 의 인라인 스크립트가 첫 화면 깜빡임을 막는다).
 */
import { ref } from 'vue'
import { defineStore } from 'pinia'

export type Theme = 'dark' | 'light'
const KEY = 'ams-theme'

export const useThemeStore = defineStore('theme', () => {
  const saved = (typeof localStorage !== 'undefined' && localStorage.getItem(KEY)) as Theme | null
  const theme = ref<Theme>(saved === 'light' ? 'light' : 'dark')

  function apply() {
    document.documentElement.classList.toggle('dark', theme.value === 'dark')
  }

  function set(next: Theme) {
    theme.value = next
    localStorage.setItem(KEY, next)
    apply()
  }

  function toggle() {
    set(theme.value === 'dark' ? 'light' : 'dark')
  }

  return { theme, apply, set, toggle }
})
