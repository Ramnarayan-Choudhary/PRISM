import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      // REST API
      '/api': {
        target: 'http://127.0.0.1:5001',
        changeOrigin: true,
      },
      // Socket.IO — must proxy both HTTP polling and WebSocket upgrade
      '/socket.io': {
        target: 'http://127.0.0.1:5001',
        changeOrigin: true,
        ws: true,
        // Keep the /socket.io path prefix when forwarding
        rewrite: (path) => path,
      },
    },
  },
})
