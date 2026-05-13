/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        display: ['"Playfair Display"', 'serif'],
        body: ['"DM Sans"', 'sans-serif'],
      },
      colors: {
        espresso: '#1C0A00',
        roast:    '#2A1205',
        caramel:  '#C68B59',
        cream:    '#F5ECD7',
      },
      keyframes: {
        fadeUp:   { from: { opacity: '0', transform: 'translateY(10px)' }, to: { opacity: '1', transform: 'translateY(0)' } },
        pulseDot: { '0%,80%,100%': { transform: 'scale(0.6)', opacity: '0.4' }, '40%': { transform: 'scale(1)', opacity: '1' } },
      },
      animation: {
        'fade-up':   'fadeUp 0.3s ease-out',
        'pulse-dot': 'pulseDot 1.4s infinite',
      }
    }
  },
  plugins: []
}
