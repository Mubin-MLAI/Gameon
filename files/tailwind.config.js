/** Brand tokens live here once; reuse them via utility classes (bg-turf, text-ember, font-display...) */
module.exports = {
  content: ['./*.html', './js/**/*.js'],
  theme: {
    extend: {
      colors: {
        night: '#171512',          // page background
        panel: '#211e19',          // cards / surfaces
        turf: { DEFAULT: '#D9AA52', soft: '#F3D28B', deep: '#4A3215' },
        ember: '#B8793E',          // secondary accent (bronze)
        volt: '#FFF0C2',           // tertiary accent (warm ivory)
      },
      fontFamily: {
        display: ['"Bebas Neue"', 'Impact', 'sans-serif'],
        sans: ['Inter', 'system-ui', 'sans-serif'],
      },
      boxShadow: {
        glow: '0 0 30px rgba(217,170,82,.35)',
        'glow-lg': '0 0 70px rgba(217,170,82,.45)',
      },
      keyframes: {
        float: { '0%,100%': { transform: 'translateY(0) rotate(0)' }, '50%': { transform: 'translateY(-22px) rotate(8deg)' } },
        marquee: { from: { transform: 'translateX(0)' }, to: { transform: 'translateX(-50%)' } },
        gradientShift: { '0%,100%': { backgroundPosition: '0% 50%' }, '50%': { backgroundPosition: '100% 50%' } },
      },
      animation: {
        float: 'float 6s ease-in-out infinite',
        marquee: 'marquee 22s linear infinite',
        gradient: 'gradientShift 8s ease infinite',
      },
    },
  },
  plugins: [],
};
