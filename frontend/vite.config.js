// vite.config.js - build and dev server settings for the Vue frontend
// Read by `npm run dev` and `npm run build`, nothing imports it
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  server: { port: 5173 }, // backend only allows CORS from this origin
})
