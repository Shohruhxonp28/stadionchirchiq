/** @type {import('tailwindcss').Config} */
const withVar = (name) => `rgb(var(--${name}) / <alpha-value>)`

export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        bg: withVar('bg'),
        surface: withVar('surface'),
        surface2: withVar('surface-2'),
        ink: withVar('ink'),
        muted: withVar('muted'),
        line: withVar('line'),
        accent: withVar('accent'),
        onaccent: withVar('on-accent'),
      },
      fontFamily: {
        sans: ['"Work Sans"', 'system-ui', '-apple-system', 'Segoe UI', 'Roboto', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
