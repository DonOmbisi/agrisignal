import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        primary: "#1B4332",
        secondary: "#2D6A4F",
        accent: "#D97706",
        danger: "#DC2626",
        success: "#16A34A",
        background: "#F9FAFB",
        card: "#FFFFFF",
        border: "#E5E7EB",
        text: "#111827",
      },
    },
  },
  plugins: [],
};
export default config;
