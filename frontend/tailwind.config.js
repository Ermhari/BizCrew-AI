/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // Locked Color System
        bg: {
          ivory: '#F7F6F1',
          surface: '#FFFFFF',
          sage: '#E8F1EE',
        },
        brand: {
          navy: '#123B3A',
          hover: '#0C2827',
          subtle: '#1B4E4D',
        },
        action: {
          teal: '#087F73',
          hover: '#066B61',
          soft: '#E7F4F1',
        },
        ink: {
          charcoal: '#182326',
          slate: '#667477',
          muted: '#94A0A3',
        },
        border: {
          warm: '#E3E5E0',
          subtle: '#EEF0EB',
        },
        status: {
          green: '#2F6B57',
          greenBg: '#EDF5F1',
          greenBorder: '#CCE4DA',
          amber: '#A77A2B',
          amberBg: '#FAF5EA',
          amberBorder: '#F2DEB5',
          red: '#A84B4B',
          redBg: '#FBF0F0',
          redBorder: '#F2C7C7',
        },
        accent: {
          gold: '#C89B4C',
          goldSoft: '#FAF4E8',
        },
      },
      fontFamily: {
        sans: ['Inter', '-apple-system', 'BlinkMacSystemFont', 'Segoe UI', 'Roboto', 'sans-serif'],
      },
      borderRadius: {
        btn: '8px',
        card: '10px',
        panel: '12px',
        dialog: '14px',
      },
      boxShadow: {
        subtle: '0 1px 2px 0 rgba(18, 59, 58, 0.04)',
        card: '0 1px 3px 0 rgba(18, 59, 58, 0.04), 0 1px 2px -1px rgba(18, 59, 58, 0.02)',
        elevated: '0 4px 6px -1px rgba(18, 59, 58, 0.05), 0 2px 4px -2px rgba(18, 59, 58, 0.03)',
        dialog: '0 12px 30px -6px rgba(18, 59, 58, 0.12), 0 6px 12px -4px rgba(18, 59, 58, 0.08)',
      },
    },
  },
  plugins: [],
}
