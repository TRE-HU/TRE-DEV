import type { Page } from '@playwright/test'
import { fileURLToPath } from 'node:url'

export const demoCsv = fileURLToPath(new URL('../fixtures/kisumu-demo.csv', import.meta.url))
export const missingDateCsv = fileURLToPath(new URL('../fixtures/kisumu-missing-date.csv', import.meta.url))

export async function selectDemoCsv(page: Page, path = demoCsv) {
  await page.getByLabel('Dataset file', { exact: true }).setInputFiles(path)
  await page.getByLabel('Schema profile').selectOption('kisumu')
  await page.getByLabel('This file contains synthetic data only').check()
}
