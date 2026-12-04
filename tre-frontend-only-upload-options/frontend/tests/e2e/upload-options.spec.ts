import { expect, test, type Page } from '@playwright/test'
import { fileURLToPath } from 'node:url'
import { demoCsv, selectDemoCsv } from './upload-fixtures'

const delhiCsv = fileURLToPath(new URL('../fixtures/delhi-demo.csv', import.meta.url))
const termsCsv = fileURLToPath(new URL('../fixtures/local-terms.csv', import.meta.url))
// The real MyMemory reply for "जी हाँ" (Hindi, a polite "yes"), checked on 2026-12-03.
const myMemoryReply = { responseData: { translatedText: 'Hell yeah.&#10;', match: 0.97 }, responseStatus: 200, quotaFinished: false }

async function translator(page: Page, reachable = true) {
  const sent: string[] = []
  await page.route('https://api.mymemory.translated.net/**', route => {
    sent.push(route.request().url())
    return reachable
      ? route.fulfill({ json: myMemoryReply, headers: { 'Access-Control-Allow-Origin': '*' } })
      : route.abort()
  })
  return sent
}
async function openUpload(page: Page) {
  await page.goto('/')
  await page.getByRole('button', { name: 'Sign in as demo coordinator' }).click()
  await page.getByRole('link', { name: 'Upload dataset' }).click()
}

test('Option A: Hindi answers are confirmed one at a time, with the online translator for an unknown word', async ({ page }) => {
  test.slow()
  const sent = await translator(page)
  await openUpload(page)
  await expect(page.getByRole('heading', { name: 'Option A · Translate answers to English' })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Option B · Local definitions (optional)' })).toBeVisible()
  await selectDemoCsv(page, delhiCsv)
  await page.getByRole('button', { name: 'Upload dataset' }).click()

  const prompt = page.locator('dialog.question-prompt')
  await expect(prompt).toBeVisible()
  await expect(prompt).toContainText('of 7')
  for (let question = 0; question < 7; question++) {
    await expect(prompt.locator('.question-progress')).toContainText('Question ' + (question + 1) + ' of 7')
    const title = await prompt.getByRole('heading').innerText()
    if (title.includes('जी हाँ')) {
      await expect(prompt).toContainText('not in the built-in dictionary')
      await expect(prompt.getByLabel('Language of this answer')).toHaveValue('hi')
      await prompt.getByRole('button', { name: 'Ask the online translator' }).click()
      await expect(prompt).toContainText('Online translator says: “Hell yeah.” → suggested answer: Yes')
      await expect(prompt.getByRole('radio', { name: 'Yes', exact: true })).toBeChecked()
    } else if (title.includes('at your site')) {
      await prompt.getByRole('button', { name: /Save and/ }).click()
      await expect(prompt.getByRole('alert')).toContainText('Type a definition, or press Skip.')
      await prompt.getByLabel('Definition').fill('Lower than detectable limit')
    } else {
      await expect(prompt).toContainText('from the built-in dictionary')
      await expect(prompt.getByRole('radio', { checked: true })).toHaveCount(1)
    }
    await prompt.getByRole('button', { name: /Save and/ }).click()
  }
  await expect(prompt).toHaveCount(0)

  // Only the one unknown word, and its language, went to the translator.
  expect(sent).toHaveLength(1)
  expect(decodeURIComponent(sent[0])).toContain('q=जी हाँ&langpair=hi|en')
  const table = page.locator('.answer-translations')
  await expect(table.getByRole('row', { name: /जी हाँ/ })).toContainText('online translator, confirmed by Dr. Amina Kamau')
  await expect(table.getByRole('row', { name: /पता नहीं/ })).toContainText("Don't know (left blank)")
  await expect(page.getByText('question(s) about this dataset still need an answer')).toHaveCount(0)

  await page.getByRole('navigation', { name: 'Dataset panels' }).getByRole('link', { name: 'Preparation' }).click()
  await page.getByRole('button', { name: 'Prepare analysis dataset' }).click()
  await expect(page.getByText('Analysis ready', { exact: true })).toBeVisible()
})

test('Option B: a definitions file answers local terms up front; a wrong file is refused', async ({ page }) => {
  await openUpload(page)
  await page.getByLabel('Local terms file').setInputFiles({ name: 'terms.csv', mimeType: 'text/csv', buffer: Buffer.from('word,meaning\nLDL,x\n') })
  await expect(page.locator('[data-screen="S-03e"]')).toContainText('needs two columns named term and definition')
  await page.getByLabel('Local terms file').setInputFiles(termsCsv)
  await expect(page.getByText('2 definition(s)')).toBeVisible()
  await selectDemoCsv(page, demoCsv)
  await page.getByRole('button', { name: 'Upload dataset' }).click()
  await expect(page.getByText('Simulated upload completed.')).toBeVisible()
  // LDL was already defined by the file, so nothing is left to ask.
  await expect(page.locator('dialog.question-prompt')).toHaveCount(0)
  await page.getByRole('link', { name: 'Document local terms' }).click()
  await expect(page.getByText(/LDL\s+Lower than detectable limit/)).toBeVisible()
  await expect(page.getByText(/LTFU\s+Lost to follow-up/)).toBeVisible()
})

test('when the translator cannot be reached, the coordinator chooses the answer and can come back later', async ({ page }) => {
  await translator(page, false)
  await openUpload(page)
  await selectDemoCsv(page, delhiCsv)
  await page.getByRole('button', { name: 'Upload dataset' }).click()
  const prompt = page.locator('dialog.question-prompt')
  for (let question = 1; !(await prompt.getByRole('heading').innerText()).includes('जी हाँ'); question++) {
    await prompt.getByRole('button', { name: 'Skip' }).click()
    await expect(prompt.locator('.question-progress')).toContainText('Question ' + (question + 1) + ' of')
  }
  await prompt.getByRole('button', { name: 'Ask the online translator' }).click()
  await expect(prompt.getByRole('alert')).toContainText('Choose the answer yourself.')
  await prompt.getByRole('radio', { name: 'Yes', exact: true }).check()
  await prompt.getByRole('button', { name: /Save and/ }).click()
  await prompt.getByRole('button', { name: 'Finish later' }).click()
  await expect(prompt).toHaveCount(0)
  const reminder = page.getByRole('button', { name: /Answer \d+ open question\(s\)/ })
  await expect(reminder).toBeVisible()
  await reminder.click()
  await expect(page.locator('dialog.question-prompt')).toBeVisible()
  await expect(page.locator('.answer-translations').getByRole('row', { name: /जी हाँ/ })).toContainText('Dr. Amina Kamau')
})
