import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/auth': 'http://127.0.0.1:8000',
      '/businesses': 'http://127.0.0.1:8000',
      '/workflows': 'http://127.0.0.1:8000',
      '/approvals': 'http://127.0.0.1:8000',
      '/activity': 'http://127.0.0.1:8000',
      '/health': 'http://127.0.0.1:8000',
      '/voice': 'http://127.0.0.1:8000',
      '/api': 'http://127.0.0.1:8000',
    },
  },
})
