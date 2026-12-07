/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        "primary": "#005c55",
        "primary-container": "#0f766e",
        "on-primary": "#ffffff",
        "on-primary-container": "#a3faef",
        "primary-fixed": "#9cf2e8",
        "on-primary-fixed": "#00201d",
        "secondary": "#006399",
        "secondary-fixed": "#cde5ff",
        "on-secondary-fixed": "#001d32",
        "on-secondary-fixed-variant": "#004b74",
        "tertiary": "#863b00",
        "tertiary-fixed": "#ffdbca",
        "on-tertiary-fixed": "#331200",
        "error": "#ba1a1a",
        "error-container": "#ffdad6",
        "on-error": "#ffffff",
        "on-error-container": "#93000a",
        "surface": "#f8f9ff",
        "surface-container-lowest": "#ffffff",
        "surface-container-low": "#eff4ff",
        "surface-container": "#e6eeff",
        "surface-container-high": "#dde9ff",
        "surface-container-highest": "#d5e3fd",
        "on-surface": "#0d1c2f",
        "on-surface-variant": "#3e4947",
        "outline": "#6e7977",
        "outline-variant": "#bdc9c6"
      },
      fontFamily: {
        sans: ["Work Sans", "sans-serif"],
        mono: ["JetBrains Mono", "monospace"],
        urdu: ["Noto Sans Arabic", "Gulzar", "Work Sans"]
      }
    },
  },
  plugins: [],
}
