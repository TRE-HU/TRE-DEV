import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// Test origins use browser interception and cannot inherit the development API proxy or local settings.
export default defineConfig({
  plugins: [react()],
  envDir: false,
})
