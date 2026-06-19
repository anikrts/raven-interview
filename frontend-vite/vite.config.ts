import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/extract': 'http://localhost:8000',
      '/query': 'http://localhost:8000',
      '/feedback': 'http://localhost:8000',
      '/document': 'http://localhost:8000',
    }
  }
})
