/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        "primary": "#0E6254",
        "primary-dark": "#094338",
        "primary-container": "#147B6A",
        "on-primary": "#ffffff",
        "on-primary-container": "#d6f5ee",
        "primary-fixed": "#d8f0ea",
        "on-primary-fixed": "#07342c",
        "navy": "#122943",
        "navy-dark": "#0B1B30",
        "navy-light": "#1B3B5C",
        "secondary": "#1A5B8A",
        "secondary-fixed": "#dcebfa",
        "on-secondary-fixed": "#0c2c46",
        "on-secondary-fixed-variant": "#144870",
        "tertiary": "#9A4A07",
        "tertiary-fixed": "#FEF0D8",
        "on-tertiary-fixed": "#4a2303",
        "error": "#C53030",
        "error-container": "#FEE2E2",
        "on-error": "#ffffff",
        "on-error-container": "#8A1C1C",
        "surface": "#F3F7F9",
        "surface-container-lowest": "#ffffff",
        "surface-container-low": "#F4F7FA",
        "surface-container": "#E9F0F4",
        "surface-container-high": "#E2EBF0",
        "surface-container-highest": "#D6E2E8",
        "on-surface": "#0F1F33",
        "on-surface-variant": "#4D6075",
        "outline": "#76879B",
        "outline-variant": "#DCE5EB"
      },
      fontFamily: {
        sans: ["Work Sans", "Segoe UI", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "Consolas", "monospace"],
        urdu: ["Noto Sans Arabic", "Gulzar", "Work Sans", "sans-serif"]
      },
      boxShadow: {
        "card": "0 1px 3px rgba(15, 31, 51, 0.05), 0 4px 14px rgba(15, 31, 51, 0.03)",
        "card-hover": "0 4px 12px rgba(15, 31, 51, 0.08)"
      }
    },
  },
  plugins: [],
}
