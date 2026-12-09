/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./app/**/*.{ts,tsx}", "./lib/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#f4f0e6",
        mute: "#cfc6b6",
        paper: "#14120e",
        panel: "#1e1b16",
        panel2: "#28241c",
        line: "#3d362c",
        amber: "#e6a23c",
        moss: "#9bb56f",
      },
      fontFamily: {
        sans: ["Inter", "Liberation Sans", "DejaVu Sans", "sans-serif"],
        serif: ["Liberation Serif", "DejaVu Serif", "Georgia", "serif"],
        mono: ["JetBrains Mono", "Liberation Mono", "DejaVu Sans Mono", "monospace"],
      },
      boxShadow: {
        frame: "0 18px 50px rgba(0, 0, 0, 0.28)",
      },
    },
  },
  plugins: [],
};
