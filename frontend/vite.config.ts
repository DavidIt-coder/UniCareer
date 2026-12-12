import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

const proxy = { '/api': 'http://127.0.0.1:18001' }
export default defineConfig({
  plugins: [vue()],
  server: { port: 18081, proxy },
  preview: { proxy },
})
