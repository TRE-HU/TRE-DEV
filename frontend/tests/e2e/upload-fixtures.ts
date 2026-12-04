import type { Page } from '@playwright/test'
import { fileURLToPath } from 'node:url'

export const demoCsv = fileURLToPath(new URL('../fixtures/kisumu-demo.csv', import.meta.url))
export const missingDateCsv = fileURLToPath(new URL('../fixtures/kisumu-missing-date.csv', import.meta.url))

export async function selectDemoCsv(page: Page, path = demoCsv) {
  await page.getByLabel('Dataset file', { exact: true }).setInputFiles(path)
  await page.getByLabel('Schema profile').selectOption('kisumu')
  await page.getByLabel('This file contains synthetic data only').check()
}

/** After a checked upload with open questions, a prompt opens. These tests answer on the S-05 screen instead. */
export async function answerQuestionsLater(page: Page) {
  const prompt = page.locator('dialog.question-prompt')
  await prompt.waitFor({ state: 'visible' })
  await prompt.getByRole('button', { name: 'Finish later' }).click()
  await prompt.waitFor({ state: 'detached' })
}
