import { defineConfig, devices } from '@playwright/test';
import * as path from 'path';

const executablePath = path.join(
  process.env.LOCALAPPDATA || '',
  'ms-playwright',
  'chromium-1248',
  'chrome-win64',
  'chrome.exe'
);

export default defineConfig({
  testDir: './e2e',
  fullyParallel: false,
  forbidOnly: !!process.env.CI,
  retries: 0,
  workers: 1,
  reporter: [['list'], ['html', { outputFolder: 'playwright-report', open: 'never' }]],
  use: {
    baseURL: 'http://localhost:5173',
    trace: 'on-first-retry',
    screenshot: 'on',
    video: 'off',
    launchOptions: {
      executablePath,
      headless: true,
      args: ['--no-sandbox', '--disable-setuid-sandbox']
    }
  },
  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
    },
  ],
});
