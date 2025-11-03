/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        'user-bg': '#ffffff',
        'user-text': '#353740',
        'ai-bg': '#f7f7f8',
        'ai-text': '#353740',
        'accent': '#10a37f',
        'accent-hover': '#0d8f6e',
        'border': '#e5e5e6',
      },
    },
  },
  plugins: [],
}

