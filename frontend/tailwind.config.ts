import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        canvas: "#f8f6f0",
        surface: "#ffffff",
        ink: "#242620",
        muted: "#625f56",
        line: "#dedbd1",
        hover: "#f0ede4",
        accent: "#285a43",
        "accent-strong": "#1d4533",
        "accent-soft": "#e8f1e9",
        "accent-line": "#b7cebd",
        success: "#2c6247",
        "success-soft": "#dceee2",
        "success-line": "#bacfc0",
        warning: "#81520f",
        "warning-soft": "#f8ebce",
        "warning-line": "#dbc59b",
        danger: "#963d35",
        "danger-soft": "#f6e3df",
        "danger-line": "#debcb5",
        background: "var(--background)",
        foreground: "var(--foreground)",
      },
    },
  },
  plugins: [],
};
export default config;
