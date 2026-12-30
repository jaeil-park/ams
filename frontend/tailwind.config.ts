import type { Config } from 'tailwindcss'

const token = (name: string) => `rgb(var(--c-${name}) / <alpha-value>)`

export default {
  darkMode: 'class',
  content: [
    './index.html',
    './src/**/*.{vue,js,ts,jsx,tsx}',
  ],
  theme: {
    extend: {
      colors: {
        // 테마 토큰 (main.css 의 --c-* , 다크/라이트에 따라 바뀜)
        bg: token('bg'),
        surface: { DEFAULT: token('surface'), 2: token('surface-2'), 3: token('surface-3') },
        line: { DEFAULT: token('line'), 2: token('line-2') },
        ink: { DEFAULT: token('ink'), 2: token('ink-2'), 3: token('ink-3'), 4: token('ink-4') },
        brand: { DEFAULT: token('accent'), 2: token('accent-2'), on: token('on-accent') },
        hover: token('hover'),
        side: token('side'),
        sidebar: '#0F172A',
        accent: '#2563EB',
        // Status colors
        'status-stock': '#10B981',     // emerald — 재고
        'status-reserved': '#F59E0B',  // amber — 예약
        'status-delivered': '#3B82F6', // blue — 납품완료
        'status-rma': '#F43F5E',       // rose — RMA
        'status-progress': '#06B6D4',  // cyan — 진행중
        'status-waiting': '#F97316',   // orange — 대기
        'status-part': '#8B5CF6',      // violet — 파트
      },
      // 글자 크기 — 전체 화면 글자를 키우거나 줄일 때는 여기 값을 바꾼다
      fontSize: {
        '4xs': ['14px', '1.45'],
        '3xs': ['14px', '1.45'],
        '2xs': ['14px', '1.45'],
        xs: ['14px', '1.45'],
        sm: ['15.5px', '1.5'],
        base: ['17px', '1.55'],
        lg: ['19px', '1.5'],
        xl: ['23px', '1.35'],
        '2xl': ['28px', '1.3'],
      },
      fontFamily: {
        sans: ['Noto Sans KR', 'Pretendard', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'Noto Sans KR', 'ui-monospace', 'monospace'],
      },
    },
  },
  plugins: [],
} satisfies Config
