import { expect, test } from '@playwright/test'
import { answerQuestionsLater, selectDemoCsv } from './upload-fixtures'
import { assertCsrfRequest, seedCsrfCookie } from './csrf-fixture'

test('coordinator dataset activity follows real simulated transitions in reverse chronological order', async ({ page }, info) => {
  test.slow()
  await page.goto('/')
  await page.getByRole('button', { name: 'Sign in as demo coordinator' }).click()
  await page.getByRole('link', { name: 'Upload dataset' }).click()
  await selectDemoCsv(page)
  await page.getByRole('button', { name: 'Upload dataset' }).click()
  await answerQuestionsLater(page)
  await expect(page.getByText('Simulated upload completed.')).toBeVisible()
  await expect(page.getByText('Server upload receipt')).toHaveCount(0)
  await page.getByRole('link', { name: 'Document local terms' }).click()
  await page.getByLabel('Definition').fill('Lower than detectable limit')
  await page.getByRole('button', { name: 'Save term and continue' }).click()
  await page.getByRole('button', { name: 'Prepare analysis dataset' }).click()
  await expect(page.getByText('Analysis ready', { exact: true })).toBeVisible()
  await page.getByRole('link', { name: 'Dataset activity' }).click()
  const table = page.getByRole('table', { name: 'Activity records' })
  await expect(table.locator('tbody tr')).toHaveCount(5)
  await expect(table.locator('tbody tr td:nth-child(4)')).toContainText([
    'Dataset prepared', 'Dataset processing started', 'Local term documented', 'Dataset validated', 'Dataset uploaded',
  ])
  await expect(table.getByRole('button', { name: /delete|edit/i })).toHaveCount(0)
  await page.screenshot({ path: info.outputPath('dataset-activity.png'), animations: 'disabled' })
  await page.getByLabel('Action filter').fill('validated')
  await page.getByRole('button', { name: 'Apply filters' }).click()
  await expect(table.locator('tbody tr')).toHaveCount(1)
  await expect(table).toContainText('Dataset validated')
  await page.goto('/activity/downloads')
  await expect(page.getByRole('heading', { name: 'Workspace access denied' })).toBeVisible()
})

test('server upload receipt and storage fields are displayed and scoped activity handles errors and denial', async ({ page }) => {
  const origin = 'http://127.0.0.1:4176'
  await seedCsrfCookie(page, origin)
  const record = { datasetId: 'sent', filename: 'synthetic.csv', status: 'Checked', issues: [], localTerms: [] }
  await page.route('**/api/v1/me', route => route.fulfill({ json: { userId: 'test', displayName: 'Test Coordinator', role: 'Coordinator' } }))
  await page.route('**/api/v1/coordinator/datasets', async route => {
    expect(route.request().method()).toBe('POST')
    await assertCsrfRequest(route.request())
    expect(route.request().headers()['content-type']).toMatch(/^multipart\/form-data; boundary=/)
    expect(route.request().postData()).toContain('filename="synthetic.csv"')
    expect(route.request().postData()).toContain('value\n1\n')
    return route.fulfill({ json: { ...record, provenance: {
      version: 'v2', uploadedAt: '2026-12-03T15:00:00Z', originalStored: true, uploadReceipt: 'server-upload-1',
      checksum: { algorithm: 'SHA-256', value: 'example-checksum' },
    } } })
  })
  await page.route('**/api/v1/coordinator/datasets/sent', route => route.fulfill({ json: record }))
  await page.route('**/api/v1/audit-receipts/server-upload-1',
    route => route.fulfill({ json: { reference: 'server-upload-1', status: 'Confirmed' } }))
  let response = 503
  await page.route('**/api/v1/coordinator/datasets/sent/activity?*', route => route.fulfill({ status: response, json: {} }))
  await page.goto(origin + '/coordinator/uploads/new')
  await page.getByLabel('Dataset file').setInputFiles({ name: 'synthetic.csv', mimeType: 'text/csv', buffer: Buffer.from('value\n1\n') })
  await page.getByRole('button', { name: 'Upload dataset' }).click()
  await expect(page.getByRole('status')).toContainText('Upload accepted by the server.')
  await expect(page.getByText('server-upload-1')).toBeVisible()
  await expect(page.getByText('Storage confirmed by the server')).toBeVisible()
  await expect(page.getByText('example-checksum')).toBeVisible()
  await page.getByRole('button', { name: 'Verify receipt' }).click()
  await expect(page.getByText('Receipt confirmed by the server.')).toBeVisible()
  await page.getByRole('link', { name: 'Dataset activity' }).click()
  await expect(page.getByRole('alert')).toContainText('service is unavailable')
  response = 403
  await page.getByRole('button', { name: 'Retry' }).click()
  await expect(page.getByRole('alert')).toContainText('do not have permission')
  await expect(page.getByRole('table', { name: 'Activity records' })).toHaveCount(0)
})

test('custodian decision history and researcher downloads show only scoped activity', async ({ page }, info) => {
  test.slow()
  await page.goto('/')
  await page.getByRole('button', { name: 'Sign in as demo custodian' }).click()
  await page.getByRole('link', { name: 'Open review queue' }).click()
  await page.getByRole('link', { name: 'Kisumu HIV & Mental Health Baseline' }).click()
  await page.getByLabel('Dataset access decision').selectOption('Denied')
  await page.getByLabel('Denial reason').fill('Outside project scope')
  await page.getByRole('button', { name: 'Save dataset decision' }).click()
  await expect(page.getByText('Outside project scope')).toBeVisible()
  await page.getByRole('button', { name: 'Request history' }).click()
  const history = page.getByRole('table', { name: 'Activity records' })
  await expect(history).toContainText('Daniel Okoro')
  await expect(history).toContainText('Denied')
  await page.screenshot({ path: info.outputPath('custodian-request-history.png'), animations: 'disabled' })
  await page.getByRole('button', { name: 'Daniel Okoro Data custodian' }).click()
  await page.getByRole('button', { name: 'Sign out' }).click()
  await page.getByRole('button', { name: 'Sign in as demo researcher' }).click()
  await page.getByRole('link', { name: 'Clinical outcomes study', exact: true }).click()
  await page.getByRole('link', { name: 'Kisumu HIV & Mental Health Baseline' }).click()
  await page.getByRole('link', { name: 'Download options' }).click()
  await page.getByRole('button', { name: 'Simulate download' }).click()
  await expect(page.getByRole('status')).toContainText('Demo download authorized.')
  await page.getByRole('link', { name: 'Download history' }).click()
  await expect(history).toContainText('Governed download')
  await expect(history).not.toContainText('Access decision')
  await page.screenshot({ path: info.outputPath('researcher-download-history.png'), animations: 'disabled' })
  await page.getByRole('link', { name: 'My activity' }).click()
  await expect(history).toContainText('Access decision')
  await expect(history).toContainText('Denied')
})
