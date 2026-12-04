import { defineConfig } from '@playwright/test'
export default defineConfig({
  testDir: './e2e', workers: 1, retries: 0, timeout: 60000,
  use: { baseURL: 'http://localhost:5174', browserName: 'chromium', channel: process.env.PLAYWRIGHT_CHANNEL || undefined, trace: 'off', screenshot: 'only-on-failure' },
})
