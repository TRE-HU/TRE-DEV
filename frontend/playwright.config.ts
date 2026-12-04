import { existsSync } from 'node:fs'
import { defineConfig } from '@playwright/test'

const chrome = 'C:/Program Files/Google/Chrome/Application/chrome.exe'
const localBrowser = process.platform === 'win32' && existsSync(chrome) ? chrome : undefined

export default defineConfig({
  testDir: './tests/e2e',
  outputDir: 'test-results',
  workers: 2,
  reporter: 'list',
  use: {
    baseURL: 'http://127.0.0.1:4175',
    browserName: 'chromium',
    launchOptions: { executablePath: process.env.TRE_CHROMIUM_EXECUTABLE || localBrowser },
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
  },
  projects: [
    { name: 'desktop-1440', use: { viewport: { width: 1440, height: 900 } } },
    { name: 'desktop-1920', use: { viewport: { width: 1920, height: 1080 } }, grep: /@visual/ },
  ],
  webServer: [
    { command: 'npm run dev:demo -- --host 127.0.0.1 --port 4175 --strictPort', url: 'http://127.0.0.1:4175' },
    { command: 'npm run dev -- --host 127.0.0.1 --port 4176 --strictPort', url: 'http://127.0.0.1:4176', env: { VITE_TRE_API_CONTRACT: 'provisional' } },
    { command: 'npm run build && npm exec vite preview -- --host 127.0.0.1 --port 4177 --strictPort',
      url: 'http://127.0.0.1:4177', env: { VITE_TRE_API_CONTRACT: 'fastapi' }, timeout: 120_000 },
  ],
})
