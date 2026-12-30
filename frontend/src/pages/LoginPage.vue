<template>
  <div class="min-h-screen flex flex-col justify-center py-12 sm:px-6 lg:px-8 font-sans" style="background: radial-gradient(900px 500px at 50% 0%, rgb(34 211 238 / .12), transparent 60%), radial-gradient(800px 500px at 50% 110%, rgb(59 130 246 / .10), transparent 60%), #070b14">
    <div class="sm:mx-auto sm:w-full sm:max-w-md">
      <!-- Logo banner -->
      <div class="mx-auto w-fit !bg-white rounded-xl px-4 py-2.5 flex items-center justify-center shadow-[0_0_40px_rgb(34_211_238/.25)]">
        <img src="@/assets/logo.png" alt="Ezenuri Logo" class="h-10 object-contain" />
      </div>
      <h2 class="mt-6 text-center text-xl font-bold tracking-tight text-white select-none">
        AMS ERP 로그인
      </h2>
      <p class="mt-2 text-center text-xs text-slate-400">
        IT 자산 관리 시스템 v{{ appVersion }}
      </p>
    </div>

    <div class="mt-8 sm:mx-auto sm:w-full sm:max-w-md">
      <div class="bg-slate-800/60 backdrop-blur py-8 px-4 shadow-2xl border border-slate-700/70 rounded-2xl sm:px-10">
        <form class="space-y-6" @submit.prevent="handleLogin">
          <!-- Error alert -->
          <div v-if="error" class="bg-rose-900/50 border border-rose-500/50 text-rose-200 text-xs px-4 py-2.5 rounded-md">
            {{ error }}
          </div>

          <!-- Email Input -->
          <div>
            <label for="email" class="block text-xs font-semibold text-slate-300">
              {{ nasLogin ? 'NAS 아이디' : '이메일 주소' }}
            </label>
            <div class="mt-1">
              <input
                id="email"
                type="text"
                autocomplete="username"
                autocapitalize="none"
                spellcheck="false"
                required
                v-model="email"
                :placeholder="nasLogin ? 'NAS 아이디를 입력하세요' : '이메일을 입력하세요'"
                @input="needOtp = false; otp = ''"
                class="block w-full px-3 py-2 text-sm border border-slate-600 rounded-md bg-slate-900 text-white placeholder-slate-500 focus:outline-none focus:ring-1 focus:ring-blue-500 focus:border-blue-500"
              />
            </div>
          </div>

          <!-- Password Input -->
          <div>
            <label for="password" class="block text-xs font-semibold text-slate-300">
              비밀번호
            </label>
            <div class="mt-1">
              <input
                id="password"
                type="password"
                autocomplete="current-password"
                required
                v-model="password"
                placeholder="••••••••"
                class="block w-full px-3 py-2 text-sm border border-slate-600 rounded-md bg-slate-900 text-white placeholder-slate-500 focus:outline-none focus:ring-1 focus:ring-blue-500 focus:border-blue-500"
              />
            </div>
          </div>

          <!-- 2단계 인증 (NAS 가 요구할 때만) -->
          <div v-if="needOtp">
            <label for="otp" class="block text-xs font-semibold text-slate-300">2단계 인증번호</label>
            <div class="mt-1">
              <input
                id="otp"
                v-model="otp"
                type="text"
                inputmode="numeric"
                autocomplete="one-time-code"
                required
                placeholder="인증 앱의 6자리 숫자"
                class="block w-full px-3 py-2 text-sm border border-slate-600 rounded-md bg-slate-900 text-white placeholder-slate-500 focus:outline-none focus:ring-1 focus:ring-blue-500 focus:border-blue-500"
              />
            </div>
          </div>

          <!-- Submit Button -->
          <div>
            <AppButton
              type="submit"
              variant="primary"
              :loading="loading"
              class="w-full flex justify-center py-2"
            >
              로그인
            </AppButton>
          </div>
        </form>
        <p v-if="nasLogin" class="mt-5 text-center text-xs text-slate-400">
          회사 NAS와 같은 아이디와 비밀번호를 사용합니다.
        </p>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useUiStore } from '@/stores/ui'
import api from '@/utils/api'
import AppButton from '@/components/common/AppButton.vue'

const router = useRouter()
const authStore = useAuthStore()
const uiStore = useUiStore()

const appVersion = import.meta.env.VITE_APP_VERSION || '1.0.0'

const email = ref('')
const password = ref('')
const error = ref<string | null>(null)
const loading = ref(false)
const nasLogin = ref(false)
const needOtp = ref(false)
const otp = ref('')

onMounted(async () => {
  try {
    nasLogin.value = !!(await api.get('/auth/config')).data.data?.nas_login
  } catch { /* 안내 문구만 달라진다 */ }
})

async function handleLogin() {
  error.value = null
  loading.value = true
  try {
    const success = await authStore.login(email.value.trim(), password.value, otp.value.trim())
    if (success) {
      uiStore.addToast('성공적으로 로그인되었습니다.', 'success')
      router.push({ name: 'dashboard' })
    }
  } catch (err: any) {
    if (err.response?.headers?.['x-auth-reason'] === 'OTP_REQUIRED') {
      const first = !needOtp.value
      needOtp.value = true
      otp.value = ''
      if (first) return
    }
    if (err.response?.data?.detail) {
      error.value = err.response.data.detail
    } else {
      error.value = '로그인 시도 중 예기치 못한 에러가 발생했습니다.'
    }
    uiStore.addToast('로그인에 실패했습니다.', 'error')
  } finally {
    loading.value = false
  }
}
</script>
