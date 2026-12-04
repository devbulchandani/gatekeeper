/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: {
          950: "#080b10",
          900: "#0b0f14",
          850: "#0e141b",
          800: "#111821",
          700: "#17202b",
          600: "#1f2a37",
          500: "#2a3644",
        },
        paper: "#e6edf3",
        muted: "#8b9bb0",
        signal: {
          pass: "#35d07f",
          warn: "#f0b429",
          fail: "#ef4444",
          idle: "#64748b",
        },
      },
      fontFamily: {
        mono: ["ui-monospace", "SFMono-Regular", "SF Mono", "Menlo", "Consolas", "monospace"],
        sans: ["ui-sans-serif", "system-ui", "-apple-system", "Segoe UI", "Roboto", "sans-serif"],
      },
      letterSpacing: {
        micro: "0.18em",
      },
    },
  },
  plugins: [],
};
