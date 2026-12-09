import type { Config } from "tailwindcss";
export default {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#192823",
        leaf: "#2c6b54",
        mint: "#e8f3ed",
        cream: "#f7f8f5",
      },
    },
  },
  plugins: [],
} satisfies Config;
