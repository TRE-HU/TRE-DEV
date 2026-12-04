import assert from 'node:assert/strict'
import { existsSync } from 'node:fs'
import { chromium, expect } from '@playwright/test'

// Run only with an isolated synthetic FastAPI deployment serving the production SPA.
const origin = new URL(process.env.TRE_LOCAL_BACKEND_URL ?? '')
assert.ok(['127.0.0.1', 'localhost'].includes(origin.hostname), 'Use an isolated loopback backend.')
const chrome = 'C:/Program Files/Google/Chrome/Application/chrome.exe'
const browser = await chromium.launch({
  executablePath: process.env.TRE_CHROMIUM_EXECUTABLE || (existsSync(chrome) ? chrome : undefined),
})
const title = 'Synthetic integration records ' + Date.now()
async function login(email, role) {
  const context = await browser.newContext()
  const response = await context.request.post(new URL('/api/v1/auth/dev-login', origin).href, { data: { email } })
  assert.equal(response.status(), 200, 'The isolated backend must use its development identity fixture.')
  const session = await context.request.get(new URL('/api/v1/auth/me', origin).href)
  assert.equal((await session.json()).role, role)
  return context.newPage()
}

try {
  const guest = await browser.newPage()
  await guest.goto(new URL('/discover', origin).href)
  await expect(guest.getByRole('button', { name: 'Sign in with your institution' })).toBeVisible()
  await expect(guest.getByRole('button', { name: /demo/i })).toHaveCount(0)

  const coordinator = await login('amina.kamau@hospital.ke', 'coordinator')
  await coordinator.goto(new URL('/coordinator/uploads/new', origin).href)
  const csv = 'patient_id,age,visit_date,score\n' + Array.from({ length: 30 }, (_, i) => 'SYN-' + i + ',35,2025-01-02,20.5').join('\n')
  await coordinator.getByLabel('Dataset file', { exact: true }).setInputFiles({
    name: 'integration-synthetic.csv', mimeType: 'text/csv', buffer: Buffer.from(csv),
  })
  await coordinator.getByLabel('Dataset title').fill(title)
  await coordinator.getByLabel('Source institution').fill('Synthetic test institution')
  await coordinator.getByRole('button', { name: 'Upload dataset' }).click()
  await expect(coordinator.getByText('30 rows × 4 columns')).toBeVisible()
  await coordinator.getByRole('navigation', { name: 'Dataset panels' }).getByRole('link', { name: 'Preparation' }).click()
  await coordinator.getByRole('button', { name: 'Prepare dictionary' }).click()
  await coordinator.getByRole('button', { name: 'Process analysis dataset' }).click()
  await expect(coordinator.getByText('Analysis ready', { exact: true })).toBeVisible()

  const researcher = await login('ezer.kang@howard.edu', 'researcher')
  await researcher.goto(new URL('/discover', origin).href)
  await researcher.getByRole('searchbox', { name: 'Search catalogue' }).fill(title)
  await researcher.getByRole('link', { name: title }).click()
  await researcher.getByRole('link', { name: 'Request access' }).click()
  await researcher.getByRole('button', { name: 'New project' }).click()
  await researcher.getByLabel('Project name').fill(title + ' project')
  await researcher.getByRole('button', { name: 'Create project' }).click()
  await researcher.getByLabel('Research purpose').fill('Validate the synthetic integration workflow.')
  await researcher.getByLabel('Expected benefit').fill('Exercise governed access and reviews.')
  await researcher.getByRole('button', { name: 'Submit request' }).click()
  await expect(researcher.getByRole('row', { name: new RegExp(title) })).toContainText('Submitted')

  const custodian = await login('daniel.okoro@nih.example', 'custodian')
  await custodian.goto(new URL('/custodian/requests', origin).href)
  await custodian.getByRole('link', { name: title }).click()
  await custodian.getByLabel('Allow governed download').check()
  await custodian.getByRole('button', { name: 'Save dataset decision' }).click()
  await expect(custodian.getByText('Download grant')).toBeVisible()

  await researcher.getByRole('button', { name: 'Refresh status' }).click()
  const request = researcher.getByRole('row', { name: new RegExp(title) })
  await expect(request).toContainText('Approved')
  await request.getByRole('link').click()
  await researcher.getByRole('link', { name: 'Explore dataset', exact: true }).click()
  await expect(researcher.getByRole('table', { name: 'Analysis results' })).toContainText('20.5')
  await researcher.getByRole('link', { name: 'Create chart', exact: true }).click()
  await researcher.getByRole('button', { name: /^Bar chart/ }).click()
  await researcher.getByLabel('X-axis').selectOption('score')
  await researcher.getByRole('button', { name: 'Generate chart' }).click()
  await expect(researcher.getByText(/30 matching records/)).toBeVisible()
  await researcher.getByRole('link', { name: 'Governed download' }).click()
  const attachment = researcher.waitForEvent('download')
  await researcher.getByRole('button', { name: 'Download analysis file' }).click()
  assert.match((await attachment).suggestedFilename(), /\.csv$/)
  await expect(researcher.getByRole('status')).toContainText('The server confirmed an audit receipt')
  await researcher.getByRole('button', { name: 'Verify receipt' }).click()
  await expect(researcher.getByText('Receipt confirmed by the server.')).toBeVisible()
  console.log('Local FastAPI browser smoke passed: identity, intake, prepare/process, discovery, project, request, review, analysis, chart, attachment and verified receipt.')
} finally {
  await browser.close()
}
