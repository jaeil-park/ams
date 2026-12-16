import { createApp } from 'vue'
import { createPinia } from 'pinia'

import App from './App.vue'
import router from './router'

import '@/assets/styles/main.css'
// 다크 테마에서 기존 화면의 라이트 색 클래스를 보정 (scripts/gen-dark-remap.cjs 로 생성)
import '@/assets/styles/theme-dark-remap.css'
import { useThemeStore } from '@/stores/theme'

const app = createApp(App)

app.use(createPinia())
app.use(router)
useThemeStore().apply()

app.mount('#app')
