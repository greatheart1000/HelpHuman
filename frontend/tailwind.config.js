/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    './index.html',
    './src/**/*.{vue,js,ts,jsx,tsx}',
    './src/pages/**/*.vue',
    './src/components/**/*.vue'
  ],
  theme: {
    extend: {
      // 无障碍设计：大字体
      fontSize: {
        'xs': ['14px', { lineHeight: '20px' }],
        'sm': ['16px', { lineHeight: '24px' }],
        'base': ['18px', { lineHeight: '28px' }],
        'lg': ['20px', { lineHeight: '30px' }],
        'xl': ['22px', { lineHeight: '32px' }],
        '2xl': ['24px', { lineHeight: '36px' }],
        '3xl': ['28px', { lineHeight: '40px' }],
        '4xl': ['32px', { lineHeight: '44px' }]
      },
      // 大按钮（老年人友好）
      spacing: {
        '18': '4.5rem',
        '20': '5rem',
        '22': '5.5rem'
      },
      minHeight: {
        '12': '3rem',
        '14': '3.5rem',
        '16': '4rem'
      },
      // 高对比度颜色
      colors: {
        primary: {
          DEFAULT: '#52C41A',
          light: '#73D13D',
          dark: '#389E0D'
        },
        danger: '#F5222D',
        warning: '#FA8C16',
        success: '#52C41A',
        text: {
          DEFAULT: '#262626',
          secondary: '#595959',
          disabled: '#BFBFBF'
        },
        bg: {
          DEFAULT: '#FFFFFF',
          secondary: '#F5F5F5',
          muted: '#FAFAFA'
        }
      },
      // 圆角（温和不尖锐）
      borderRadius: {
        'sm': '4px',
        'DEFAULT': '8px',
        'md': '12px',
        'lg': '16px',
        'xl': '24px'
      },
      // 阴影（清晰可见）
      boxShadow: {
        'sm': '0 2px 8px rgba(0, 0, 0, 0.08)',
        'DEFAULT': '0 4px 12px rgba(0, 0, 0, 0.1)',
        'md': '0 6px 16px rgba(0, 0, 0, 0.12)',
        'lg': '0 8px 24px rgba(0, 0, 0, 0.15)'
      }
    }
  },
  plugins: [],
  corePlugins: {
    preflight: false // 禁用默认重置，避免与uni-app冲突
  }
}
