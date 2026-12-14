import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// En développement, les appels à /api sont envoyés à l'API FastAPI (uvicorn sur le port 8000) :
// pas besoin de CORS côté back.
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
        rewrite: (chemin) => chemin.replace(/^\/api/, ''),
      },
    },
  },
  test: {
    environment: 'jsdom',
    setupFiles: './src/test/setup.js',
    globals: true,
  },
})
