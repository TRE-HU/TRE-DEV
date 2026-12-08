import { existsSync } from 'node:fs'
import { defineConfig } from '@playwright/test'
import { csrfCookieName } from './tests/e2e/csrf-fixture'

const chrome = 'C:/Program Files/Google/Chrome/Application/chrome.exe'
const localBrowser = process.platform === 'win32' && existsSync(chrome) ? chrome : undefined
const testEnv = {
  VITE_TRE_API_BASE: '/api/v1',
  VITE_TRE_LOGIN_URL: '/api/v1/auth/login',
  VITE_TRE_CREDENTIALS: 'same-origin',
  VITE_TRE_CSRF_COOKIE: csrfCookieName,
  VITE_TRE_ENVIRONMENT: 'production',
  VITE_TRE_TIMEOUT_MS: '60000',
}
const isolatedVite = '--config tests/vite.config.ts --host 127.0.0.1 --strictPort'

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
    { command: 'npm run dev:demo -- ' + isolatedVite + ' --port 4175', url: 'http://127.0.0.1:4175' },
    { command: 'npm run dev -- ' + isolatedVite + ' --port 4176',
      url: 'http://127.0.0.1:4176', env: { ...testEnv, VITE_TRE_API_CONTRACT: 'provisional' } },
    { command: 'npm run build -- --config tests/vite.config.ts && npm exec vite preview -- ' + isolatedVite + ' --port 4177',
      url: 'http://127.0.0.1:4177', env: { ...testEnv, VITE_TRE_API_CONTRACT: 'fastapi' }, timeout: 120_000 },
  ],
})
