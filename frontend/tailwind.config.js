/** @type {import('tailwindcss').Config} */
export default {
  darkMode: ['class'],
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    container: {
      center: true,
      padding: '1.25rem',
      screens: {
        '2xl': '1360px',
      },
    },
    extend: {
      colors: {
        navy: {
          50: '#F0F4F9',
          100: '#D9E3F0',
          200: '#B5C8E0',
          300: '#85A4CC',
          400: '#537DB3',
          500: '#2E5992',
          600: '#1D4273',
          700: '#132E53',
          800: '#0D213D',
          900: '#08162B',
          950: '#050E1C',
        },
        teal: {
          50: '#F0FDFA',
          100: '#CCFBF1',
          200: '#99F6E4',
          300: '#5EEAD4',
          400: '#2DD4BF',
          500: '#14B8A6',
          600: '#0D9488',
          700: '#0F766E',
          800: '#115E59',
          900: '#134E4A',
        },
        status: {
          green: '#16A34A',
          greenBg: '#ECFDF5',
          amber: '#D97706',
          amberBg: '#FFFBEB',
          red: '#DC2626',
          redBg: '#FEF2F2',
        },
      },
      fontFamily: {
        sans: ['"Plus Jakarta Sans"', 'Inter', 'system-ui', '-apple-system', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'ui-monospace', 'SFMono-Regular', 'monospace'],
      },
      boxShadow: {
        card: '0 1px 3px rgba(8, 22, 43, 0.06), 0 1px 2px rgba(8, 22, 43, 0.04)',
        elevated: '0 10px 30px -10px rgba(8, 22, 43, 0.14)',
      },
    },
  },
  plugins: [],
};
