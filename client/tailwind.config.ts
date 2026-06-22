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
        background: "#0B0F19",
        foreground: "#F8FAFC",
        slateObsidian: "#0B0F19",
        neonCyan: "#00F2FE",
        radiantMagenta: "#F355DA",
        limeCyber: "#39FF14",
        glassCard: "rgba(25, 32, 50, 0.65)",
        glassBorder: "rgba(255, 255, 255, 0.05)",
      },
    },
  },
  plugins: [],
};

export default config;
