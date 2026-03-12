/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        radar: {
          bg: '#0a0f1e',
          panel: '#11182d',
          panel2: '#0f1527',
          healthy: '#00ff88',
          degraded: '#ffb800',
          down: '#ff3b5c',
          info: '#46c2ff',
          text: '#d7e1ff',
          muted: '#8494c7',
        },
      },
      fontFamily: {
        sans: ['"Space Grotesk"', '"Segoe UI"', 'sans-serif'],
        mono: ['"JetBrains Mono"', '"Fira Code"', 'monospace'],
      },
      boxShadow: {
        glow: '0 0 30px rgba(0, 255, 136, 0.12)',
      },
      keyframes: {
        pulseDot: {
          '0%, 100%': { opacity: '1' },
          '50%': { opacity: '0.35' },
        },
        slideUp: {
          '0%': { opacity: '0', transform: 'translateY(16px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
      },
      animation: {
        pulseDot: 'pulseDot 1.3s infinite',
        slideUp: 'slideUp 0.4s ease-out',
      },
      backgroundImage: {
        mesh:
          'radial-gradient(circle at 20% 10%, rgba(0,255,136,0.08), transparent 28%), radial-gradient(circle at 80% 0%, rgba(70,194,255,0.12), transparent 30%), linear-gradient(160deg, #0a0f1e, #060b16)',
      },
    },
  },
  plugins: [],
}
