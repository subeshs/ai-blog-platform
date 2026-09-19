import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: "class",
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: ["var(--font-inter)", "system-ui", "sans-serif"],
        serif: ["var(--font-merriweather)", "Georgia", "Cambria", "serif"],
        mono: ["var(--font-jetbrains)", "monospace"],
      },
      colors: {
        editorial: {
          50: "#fbfbfc",
          100: "#f4f4f6",
          200: "#e6e6ea",
          300: "#d2d2d9",
          400: "#9d9da9",
          500: "#6e6e7c",
          600: "#4f4f5a",
          700: "#36363e",
          800: "#222227",
          900: "#131316",
          950: "#0b0b0d",
        },
      },
      typography: {
        DEFAULT: {
          css: {
            maxWidth: "68ch",
            color: "inherit",
            a: {
              color: "#3b82f6",
              "&:hover": {
                color: "#1d4ed8",
              },
            },
          },
        },
      },
    },
  },
  plugins: [],
};

export default config;
