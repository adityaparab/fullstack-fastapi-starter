import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    // During `yarn dev`, forward API calls to the FastAPI backend so the
    // browser talks to a single origin (no CORS needed). In production the
    // same app is served by FastAPI, so `/api` is already same-origin.
    proxy: {
      '/api': {
        target: process.env.VITE_API_PROXY ?? 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
})
