import type { Config } from "tailwindcss";

function token(name: string): string {
  return `color-mix(in srgb, var(--${name}) calc(<alpha-value> * 100%), transparent)`;
}

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        background: "var(--background)",
        foreground: "var(--foreground)",
        bg: token("bg"),
        surface: { DEFAULT: token("surface"), muted: token("surface-muted"), tint: token("surface-tint") },
        track: token("track"),
        line: { DEFAULT: token("line"), strong: token("line-strong") },
        grid: token("grid"),
        ink: {
          DEFAULT: token("ink"),
          2: token("ink-2"),
          3: token("ink-3"),
          muted: token("ink-muted"),
          faint: token("ink-faint"),
        },
        accent: { DEFAULT: token("accent"), hover: token("accent-hover"), soft: token("accent-soft") },
        critical: { bg: "#FBEAE8", fg: "#A8322A", ink: "#7A2620" },
        high: { bg: "#FCEFE0", fg: "#A35A12", ink: "#7A4A10" },
        medium: { bg: "#F6F0D8", fg: "#7A6510" },
        low: { bg: "#E7EEF5", fg: "#3F6283" },
        success: { bg: "#E3F2EA", fg: "#2F7D5B", dot: "#3D9A72", ink: "#1F5A40" },
      },
      fontFamily: {
        sans: ["var(--font-geist)", "system-ui", "sans-serif"],
        mono: ["var(--font-geist-mono)", "ui-monospace", "monospace"],
        serif: ["var(--font-serif)", "Georgia", "serif"],
      },
      borderRadius: {
        lg: "10px",
        xl: "14px",
        "2xl": "20px",
        "3xl": "24px",
        "4xl": "28px",
        "5xl": "32px",
      },
      maxWidth: {
        content: "1200px",
      },
      keyframes: {
        "alert-in": {
          "0%": { opacity: "0", transform: "translateY(-4px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        shake: {
          "0%, 100%": { transform: "translateX(0)" },
          "20%, 60%": { transform: "translateX(-4px)" },
          "40%, 80%": { transform: "translateX(4px)" },
        },
        "toast-in": {
          "0%": { opacity: "0", transform: "translateY(12px) scale(0.97)" },
          "100%": { opacity: "1", transform: "translateY(0) scale(1)" },
        },
        "toast-progress": {
          "0%": { transform: "scaleX(1)" },
          "100%": { transform: "scaleX(0)" },
        },
      },
      animation: {
        "alert-in": "alert-in 180ms ease-out",
        "alert-error-in": "alert-in 180ms ease-out, shake 320ms ease-in-out 180ms",
        "toast-in": "toast-in 220ms cubic-bezier(0.21, 1.02, 0.73, 1)",
        "toast-progress": "toast-progress linear forwards",
      },
    },
  },
  plugins: [],
};
export default config;
