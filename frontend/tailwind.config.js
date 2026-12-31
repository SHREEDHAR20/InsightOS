/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        brand: {
          50: "#eef4ff",
          100: "#d9e4ff",
          200: "#bcd0ff",
          300: "#8fb1ff",
          400: "#5b86fb",
          500: "#3560f0",
          600: "#2144d6",
          700: "#1c36ab",
          800: "#1c3187",
          900: "#1c2f6e",
        },
        ink: {
          900: "#0b1020",
          800: "#121a33",
          700: "#1c2748",
        },
      },
      fontFamily: {
        sans: ["Inter", "ui-sans-serif", "system-ui", "-apple-system", "Segoe UI", "Roboto", "sans-serif"],
      },
    },
  },
  plugins: [],
};
