// vite.config.js - build/dev-server settings for the Vue frontend.
// Where it fits: read by `npm run dev` and `npm run build`. Nothing imports it.
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  server: { port: 5173 }, // the backend allows CORS from exactly this origin
})
