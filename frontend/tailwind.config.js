/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        display: ['"Fredoka"', '"Nunito"', "ui-rounded", "system-ui", "sans-serif"],
        sans: ['"Nunito"', "ui-sans-serif", "system-ui", "sans-serif"],
      },
      animation: {
        "float-slow": "floatSlow 3.5s ease-in-out infinite",
        "pulse-ring": "pulseRing 1.4s cubic-bezier(0.24, 0, 0.38, 1) infinite",
        "wave-bar": "waveBar 0.8s ease-in-out infinite",
      },
      keyframes: {
        floatSlow: {
          "0%, 100%": { transform: "translateY(0px)" },
          "50%": { transform: "translateY(-6px)" },
        },
        pulseRing: {
          "0%": { transform: "scale(0.95)", opacity: "0.75" },
          "70%": { transform: "scale(1.22)", opacity: "0" },
          "100%": { transform: "scale(1.22)", opacity: "0" },
        },
        waveBar: {
          "0%, 100%": { transform: "scaleY(0.4)" },
          "50%": { transform: "scaleY(1)" },
        },
      },
    },
  },
  plugins: [],
};
