import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: "class",
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}", "./lib/**/*.{ts,tsx}"],
  theme: {
    container: { center: true, padding: "1rem" },
    extend: {
      colors: {
        ink: {
          900: "#0a0c10",
          800: "#0f1218",
          700: "#161a22",
          600: "#1f2531",
          500: "#2a3242",
        },
        cyan: {
          400: "#22d3ee",
          500: "#06b6d4",
        },
        accent: {
          red: "#ff3258",
          blue: "#1d4ed8",
          deep: "#0b1d4a",
        },
      },
      fontFamily: {
        sans: ["Inter", "ui-sans-serif", "system-ui", "Hiragino Sans", "Yu Gothic UI", "Meiryo", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "monospace"],
      },
      boxShadow: {
        glow: "0 0 32px 0 rgba(34, 211, 238, 0.18)",
        glowRed: "0 0 24px 0 rgba(255, 50, 88, 0.25)",
      },
      backgroundImage: {
        "grid-fade":
          "linear-gradient(rgba(34,211,238,0.06) 1px, transparent 1px), linear-gradient(90deg, rgba(34,211,238,0.06) 1px, transparent 1px)",
      },
      keyframes: {
        scan: { "0%": { transform: "translateY(-100%)" }, "100%": { transform: "translateY(100%)" } },
        flicker: { "0%,100%": { opacity: "1" }, "50%": { opacity: "0.85" } },
      },
      animation: {
        scan: "scan 4s linear infinite",
        flicker: "flicker 3s ease-in-out infinite",
      },
    },
  },
  plugins: [require("tailwindcss-animate")],
};

export default config;
