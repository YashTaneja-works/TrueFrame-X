import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// base './' lets the built files work under any path, e.g. when the backend serves them at /dashboard/.
export default defineConfig({
  base: './',
  plugins: [react()],
  server: {
    port: 3000,
    proxy: {
      '/api': { target: 'http://localhost:8000', changeOrigin: true },
      '/health': { target: 'http://localhost:8000', changeOrigin: true },
    },
  },
})
