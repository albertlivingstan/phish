/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        soc: {
          bg: '#060b16',
          panel: '#0d1526',
          border: '#1e293b',
          accent: '#06b6d4',
        },
      },
    },
  },
  plugins: [],
}
