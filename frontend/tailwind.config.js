/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        // Semantic tokens are kept from the previous theme so component code stays stable;
        // the values now express the sage / mint / gold product palette.
        ink: {
          950: "#F7FAF8",
          900: "#EDF3F0",
          850: "#E6EFEB",
          800: "#FFFFFF",
          700: "#F2F7F5",
          600: "#DCE7E2",
          500: "#C2D3CC",
        },
        paper: "#22312E",
        muted: "#6E807B",
        brand: {
          sage: "#3C5A55",
          "sage-dark": "#2F4844",
          "sage-soft": "#DCE8E4",
          gold: "#D9A441",
          "gold-soft": "#F5E6C6",
          mint: "#EDF3F0",
        },
        signal: {
          pass: "#2F8F6B",
          warn: "#C98A2E",
          fail: "#C4574B",
          idle: "#8FA29C",
        },
      },
      fontFamily: {
        sans: ["ui-sans-serif", "system-ui", "-apple-system", "Segoe UI", "Roboto", "sans-serif"],
        mono: ["ui-monospace", "SFMono-Regular", "SF Mono", "Menlo", "Consolas", "monospace"],
        display: ["Georgia", "Iowan Old Style", "Times New Roman", "serif"],
      },
      letterSpacing: {
        micro: "0.16em",
      },
      borderRadius: {
        card: "1.25rem",
        pill: "999px",
      },
      boxShadow: {
        card: "0 1px 2px rgba(34,49,46,0.04), 0 12px 32px -18px rgba(34,49,46,0.25)",
        float: "0 24px 60px -30px rgba(34,49,46,0.45)",
        sidebar: "0 30px 70px -40px rgba(34,49,46,0.55)",
      },
    },
  },
  plugins: [],
};
