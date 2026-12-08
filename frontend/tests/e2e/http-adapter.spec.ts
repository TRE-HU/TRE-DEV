import { expect, test, type Page } from '@playwright/test'
import { assertCsrfRequest, seedCsrfCookie } from './csrf-fixture'

const origin = 'http://127.0.0.1:4176'
const route = '/projects/a/datasets/b'
const user = { userId: 'test-user', displayName: 'Test Researcher', role: 'Researcher' }
const project = { projectId: 'a', title: 'Acceptance Project', createdAt: '2026-01-01' }
const dataset = { datasetId: 'b', title: 'Analysis dataset', description: 'Synthetic', readiness: 'AnalysisReady', accessStatus: 'Approved' }

test('[QA-18] real adapter handles absent service, retries, and ignores a demo role in browser storage', async ({ page }) => {
  await page.addInitScript(() => sessionStorage.setItem('tre-demo-session', 'Custodian'))
  await page.goto(origin + route + '/analysis?role=Custodian')
  await expect(page.getByRole('alert')).toContainText('unavailable')
  await expect(page.getByRole('table')).toHaveCount(0)
  await page.route('**/api/v1/me', request => request.fulfill({ status: 401, json: {} }))
  await page.getByRole('button', { name: 'Retry' }).click()
  await expect(page.getByRole('button', { name: 'Sign in with your institution' })).toBeVisible()
  await expect(page.getByRole('button', { name: /Sign in as demo/ })).toHaveCount(0)
  await expect(page.getByRole('navigation', { name: 'Main navigation' })).toHaveCount(0)
})

async function stubResearcher(page: Page) {
  await page.route('**/api/v1/me', request => request.fulfill({ json: user }))
  await page.route('**/api/v1/projects?*', request => request.fulfill({ json: { items: [project], page: 1, pageSize: 50, total: 1 } }))
  await page.route('**/api/v1' + route, request => request.fulfill({ json: dataset }))
}

test('[QA-19] HTTP download requires an authorized attachment and reports only supplied audit evidence', async ({ page }) => {
  await stubResearcher(page)
  let status = 503
  let attachment = false
  let receipt = false
  const requests: string[] = []
  await page.route('**/api/v1' + route + '/download-eligibility', request =>
    request.fulfill({ json: { eligible: true, accessStatus: 'Approved' } }))
  await page.route('**/api/v1' + route + '/downloads', async request => {
    requests.push(request.request().method())
    await assertCsrfRequest(request.request())
    await request.fulfill({
      status,
      body: status === 200 ? 'value\n1\n' : '',
      headers: {
        'Content-Type': 'text/csv',
        ...(status === 200 && { 'Content-Disposition': attachment ? 'attachment; filename="analysis.csv"' : 'attachment-preview' }),
        ...(receipt && { 'X-Audit-Receipt': 'test-receipt' }),
      },
    })
  })
  const emitted: string[] = []
  page.on('download', download => emitted.push(download.suggestedFilename()))
  await page.goto(origin + route + '/download')
  const button = page.getByRole('button', { name: 'Download analysis file' })
  await expect(button).toBeEnabled()
  await button.click()
  await expect(page.getByRole('alert')).toContainText('The request verification token is unavailable.')
  await expect(button).toBeDisabled()
  expect(requests).toEqual([])
  expect(emitted).toEqual([])
  await seedCsrfCookie(page, origin)
  await page.reload()
  await button.click()
  await expect(page.getByRole('alert')).toContainText('service is unavailable')
  status = 200
  await button.click()
  await expect(page.getByRole('alert')).toContainText('did not return a download')
  status = 403
  await button.click()
  await expect(page.getByRole('alert')).toContainText('do not have permission')
  await expect(button).toBeDisabled()
  expect(emitted).toEqual([])
  status = 200
  attachment = true
  await page.reload()
  const first = page.waitForEvent('download')
  await button.click()
  expect((await first).suggestedFilename()).toBe('analysis.csv')
  await expect(page.getByRole('status')).toContainText('Audit confirmation was not returned.')
  await expect(page.getByText('test-receipt', { exact: true })).toHaveCount(0)
  receipt = true
  const second = page.waitForEvent('download')
  await button.click()
  await second
  await expect(page.getByRole('status')).toContainText('server confirmed an audit receipt')
  await expect(page.getByText('test-receipt', { exact: true })).toBeVisible()
  expect(requests).toEqual(['POST', 'POST', 'POST', 'POST', 'POST'])
})

test('[QA-20] HTTP dictionary and grid tolerate sparse or malformed values without rendering blocked fields', async ({ page }) => {
  await seedCsrfCookie(page, origin)
  await stubResearcher(page)
  const fields = [
    { fieldId: 'age', label: 'Age', dataType: 'number' },
    { fieldId: 'date', label: 'Date', dataType: 'date' },
    { fieldId: 'flag', label: 'Flag', dataType: 'boolean' },
    { fieldId: 'secret', label: 'Blocked identifier', dataType: 'text', isIdentifier: true },
  ]
  await page.route('**/api/v1' + route + '/dictionary', request => request.fulfill({ json: { fields } }))
  await page.route('**/api/v1' + route + '/analysis-views', async request => {
    await assertCsrfRequest(request.request())
    expect(request.request().postDataJSON().selectedColumns).toEqual(['age', 'date', 'flag'])
    return request.fulfill({ json: { ...request.request().postDataJSON(), viewId: 'test-view', projectId: 'a', datasetId: 'b' } })
  })
  await page.route('**/api/v1' + route + '/analysis-views/test-view/rows?*', request => request.fulfill({
    json: { items: [{ age: { unexpected: true }, flag: null, secret: 'BLOCKED' }, { age: 0, date: '2025-01-01', flag: false }], total: 2, page: 1, pageSize: 25 },
  }))
  await page.goto(origin + route + '/analysis')
  const table = page.getByRole('table', { name: 'Analysis results' })
  await expect(table.getByRole('row').nth(1).getByRole('cell')).toHaveText(['—', '—', '—'])
  await expect(table.getByRole('row').nth(2).getByRole('cell')).toHaveText(['0', '2025-01-01', 'No'])
  await expect(table).not.toContainText('BLOCKED')
  await page.getByRole('button', { name: 'Dictionary' }).click()
  await expect(page.getByText('Blocked identifier')).toHaveCount(0)
})
