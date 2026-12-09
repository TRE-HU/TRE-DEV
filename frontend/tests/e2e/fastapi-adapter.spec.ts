import { expect, test, type Page } from '@playwright/test'
import { assertCsrfRequest, seedCsrfCookie } from './csrf-fixture'

const origin = 'http://127.0.0.1:4177'
const api = origin + '/api/v1'
const at = '2026-12-03T16:00:00Z'
const institution = 'Example Research Centre'
const user = { user_id: 'r', name: 'Researcher QA', email: 'researcher@example.test', role: 'researcher' }
const project = { project_id: 'p', title: 'Published project', description: '', owner_id: 'r', created_at: at, status: 'Active' }
const dataset = {
  dataset_id: 'd', title: 'Trial outcome summary', description: 'Approved catalogue metadata', site: institution,
  file_name: 'case-data.csv', status: 'AnalysisReady', origin_object_id: 'not-public-origin-id',
  analysis_object_id: 'separate-analysis-object', origin_sha256: 'f'.repeat(64), created_at: at, uploaded_by: 'c',
  is_prepared: true, tags: [], data_model: 'tabular', row_count: 28, column_count: 1,
  cohort_builder_enabled: true, min_cohort_size: 5,
}
const field = {
  field_name: 'score', label: 'Outcome score', data_type: 'float', allowed_values: '', notes: '',
  is_identifier: false, cohort_filter_enabled: true, translation_accepted: false,
}
const access = {
  request_id: 'a', project_id: 'p', dataset_id: 'd', requester_id: 'r', requester_name: 'Researcher QA',
  requester_institution: institution, purpose: 'Review outcomes',
  benefit: 'Inform follow-up design', status: 'Approved', download_allowed: true,
  decision_audit_reference: 'aud-decision-1', created_at: at,
}

const capture = (page: Page, path: string) => page.screenshot({ path, animations: 'disabled' })

test('built startup fails safely and discovery sends real query parameters @visual', async ({ page }, info) => {
  await page.addInitScript(() => sessionStorage.setItem('tre-demo-session', 'Researcher'))
  let identity: 'available' | 'invalid' | 'missing' = 'missing'
  await page.route(api + '/auth/me', route => route.fulfill(identity === 'available' ? { json: user }
    : identity === 'invalid' ? { json: { role: 'researcher' } } : { status: 503, json: {} }))
  await page.route(api + '/projects?*', route => route.fulfill({ json: [] }))
  await page.route(api + '/projects', route => route.fulfill({ json: [] }))
  let searched = false
  await page.route(/\/api\/v1\/datasets(?:\?.*)?$/, route => {
    const query = new URL(route.request().url()).searchParams
    expect(route.request().method()).toBe('GET')
    if (query.get('q') === 'trial') searched = true
    return route.fulfill({ json: query.get('q') === 'unknown' ? [] : [dataset] })
  })
  await page.route(api + '/datasets/d', route => route.fulfill({
    json: {
      ...dataset,
      origin_object_id: '',
      origin_sha256: '',
      check_report: {},
      answer_translations: [],
      fields: [field, { ...field, field_name: 'ccc_number', label: 'CCC number', is_identifier: true }],
      local_terms: [{ term: 'LDL', definition: 'Lower than detectable limit' }],
    },
  }))
  await page.goto(origin + '/discover?scenario=clean')
  await expect(page.getByRole('alert')).toContainText('service is unavailable')
  await expect(page.getByRole('button', { name: /demo/i })).toHaveCount(0)
  await capture(page, info.outputPath('service-unavailable.png'))
  identity = 'invalid'
  await page.getByRole('button', { name: 'Retry' }).click()
  await expect(page.getByRole('alert')).toContainText('invalid response')
  await expect(page.getByRole('navigation', { name: 'Main navigation' })).toHaveCount(0)
  identity = 'available'
  await page.getByRole('button', { name: 'Retry' }).click()
  await page.getByRole('searchbox', { name: 'Search catalogue' }).fill('trial')
  await expect.poll(() => searched).toBe(true)
  await expect(page.getByRole('link', { name: dataset.title })).toBeVisible()
  await expect(page.getByText('Demo · Synthetic data')).toHaveCount(0)
  await expect(page.getByRole('alert')).toHaveCount(0)
  await capture(page, info.outputPath('confirmed-catalogue.png'))
  await page.getByRole('link', { name: dataset.title }).click()
  await expect(page.getByRole('heading', { name: dataset.title })).toBeVisible()
  await expect(page.getByText('not-public-origin-id')).toHaveCount(0)
  await expect(page.getByText('CCC number')).toHaveCount(0)
  await expect(page.getByText('Outcome score')).toBeVisible()
  await expect(page.getByText('Lower than detectable limit')).toBeVisible()
  await expect(page.getByRole('link', { name: 'Request access' })).toBeVisible()
})

test('coordinator sends actual multipart bytes and shows only server check results @visual', async ({ page }, info) => {
  await seedCsrfCookie(page, origin)
  const base = { ...dataset, title: 'Local file', file_name: 'selected.csv', status: 'CheckFailed', is_prepared: false,
    check_report: { row_count: 1, column_count: 1, headers: ['score'],
      blocking_errors: ["Required column 'visit_date' is missing"], warnings: [], missing_value_counts: {} },
    fields: [], local_terms: [] }
  await page.route(api + '/auth/me', route => route.fulfill({ json: { ...user, user_id: 'c', role: 'coordinator', name: 'Coordinator QA' } }))
  await page.route(api + '/coordinator/datasets', route => route.fulfill({ json: [base] }))
  await page.route(api + '/coordinator/datasets/d', route => route.fulfill({ json: base }))
  let attempts = 0
  await page.route(api + '/datasets/upload', async route => {
    const upload = route.request()
    expect(upload.method()).toBe('POST')
    await assertCsrfRequest(upload)
    expect(upload.headers()['content-type']).toMatch(/^multipart\/form-data; boundary=/)
    const body = upload.postData()
    expect(body).toContain('filename="selected.csv"')
    expect(body).toContain('score\n25\n')
    expect(body).toContain('name="site"')
    expect(body).toContain(institution)
    attempts++
    return route.fulfill(attempts === 1
      ? { status: 413, json: { error: { code: 'payload_too_large', message: 'Internal implementation details' } } }
      : { status: 201, json: base })
  })
  await page.goto(origin + '/coordinator/uploads/new')
  await page.getByLabel('Dataset file', { exact: true }).setInputFiles({ name: 'selected.csv', mimeType: 'text/csv', buffer: Buffer.from('score\n25\n') })
  await page.getByLabel('Dataset title').fill('Local file')
  await page.getByLabel('Source institution').fill(institution)
  await expect(page.getByLabel('Schema profile')).toHaveCount(0)
  await page.getByRole('button', { name: 'Upload dataset' }).click()
  await expect(page.getByRole('alert')).toContainText('exceeds the service upload limit')
  await expect(page.getByText('Internal implementation details')).toHaveCount(0)
  expect(attempts).toBe(1)
  await page.getByRole('button', { name: 'Upload dataset' }).click()
  await expect(page.getByText("Required column 'visit_date' is missing")).toBeVisible()
  await expect(page.getByText('Storage confirmed by the server')).toHaveCount(0)
  await capture(page, info.outputPath('server-check-report.png'))
})

test('project views paginate existing AnalysisView, render complete-view charts and verified download receipts @visual', async ({ page }, info) => {
  await seedCsrfCookie(page, origin)
  await page.route(api + '/auth/me', route => route.fulfill({ json: user }))
  await page.route(api + '/projects', route => route.fulfill({ json: [project] }))
  await page.route(api + '/datasets', route => route.fulfill({ json: [dataset] }))
  await page.route(api + '/projects/p/datasets/d/dictionary', route => route.fulfill({
    json: { project_id: 'p', dataset_id: 'd', fields: [field] },
  }))
  await page.route(api + '/access-requests?*', route => {
    expect(new URL(route.request().url()).searchParams.get('project_id')).toBe('p')
    return route.fulfill({ json: [access] })
  })
  let viewsCreated = 0
  let requestedPage = 0
  await page.route(api + '/projects/p/views', async route => {
    expect(route.request().method()).toBe('POST')
    await assertCsrfRequest(route.request())
    const body = route.request().postDataJSON()
    expect(body).toMatchObject({ dataset_id: 'd', selected_columns: ['score'], row_filters: [], limit: 25, offset: 0 })
    viewsCreated++
    return route.fulfill({ status: 201, json: { view_id: 'v-1', project_id: 'p', dataset_id: 'd',
      selected_columns: ['score'], matched_row_count: 28, suppressed: false,
      rows: Array.from({ length: 25 }, () => ({ score: '25.5' })) } })
  })
  await page.route(/\/api\/v1\/projects\/p\/views\/v-1\/rows\?/, route => {
    expect(route.request().method()).toBe('GET')
    const query = new URL(route.request().url()).searchParams
    requestedPage = Number(query.get('page'))
    return route.fulfill({ json: {
      items: Array.from({ length: 3 }, () => ({ score: '25.5' })),
      total: 28, page: requestedPage, pageSize: 25, suppressed: false,
    } })
  })
  await page.route(api + '/projects/p/views/v-1/charts', async route => {
    expect(route.request().method()).toBe('POST')
    await assertCsrfRequest(route.request())
    expect(route.request().postDataJSON()).toMatchObject({ chart_type: 'bar', x_field: 'score', aggregation: 'count' })
    return route.fulfill({ status: 201, json: {
      spec: { project_id: 'p', view_id: 'v-1' },
      data: { series: [{ label: '25.5', value: 28, count: 28 }] },
    } })
  })
  let allowed = false
  await page.route(api + '/projects/p/datasets/d/download', route => {
    expect(route.request().method()).toBe('GET')
    return route.fulfill(allowed ? { body: 'score\n25.5\n', contentType: 'text/csv', headers: {
      'Content-Disposition': "attachment; filename*=UTF-8''approved%20analysis.csv",
      'X-TRE-Object-SHA256': 'a'.repeat(64),
      'X-Audit-Receipt': 'aud-dl-1',
    } } : { status: 403, json: {} })
  })
  await page.route(api + '/audit-receipts/aud-dl-1', route => route.fulfill({
    json: { reference: 'aud-dl-1', status: 'Confirmed', at },
  }))
  await page.route(api + '/projects/p/datasets/d/data-use-agreement', route => route.fulfill({
    json: { project_id: 'p', dataset_id: 'd', required: false, terms_version: '2026-12', terms: 'Terms', accepted: false, accepted_at: null },
  }))
  await page.route(/\/api\/v1\/airlock\/exports\?/, route => route.fulfill({ json: [] }))
  await page.goto(origin + '/projects/p/datasets/d/analysis')
  await expect(page.getByRole('table', { name: 'Analysis results' })).toContainText('25.5')
  await page.getByRole('button', { name: 'Next' }).click()
  await expect.poll(() => requestedPage).toBe(2)
  expect(viewsCreated).toBe(1)
  await expect(page.getByRole('table', { name: 'Analysis results' })).toContainText('28')
  await page.getByRole('link', { name: 'Create chart', exact: true }).click()
  await page.getByRole('button', { name: /^Bar chart/ }).click()
  await page.getByLabel('X-axis').selectOption('score')
  await page.getByRole('button', { name: 'Generate chart' }).click()
  await expect(page.getByText(/28 matching records/)).toBeVisible()
  await capture(page, info.outputPath('server-chart.png'))
  await page.getByRole('link', { name: 'Governed download' }).click()
  let emitted = 0
  page.on('download', () => emitted++)
  await page.getByRole('button', { name: 'Download analysis file' }).click()
  await expect(page.getByRole('alert')).toContainText('do not have permission')
  expect(emitted).toBe(0)
  allowed = true
  await page.reload()
  const download = page.waitForEvent('download')
  await page.getByRole('button', { name: 'Download analysis file' }).click()
  expect((await download).suggestedFilename()).toBe('approved analysis.csv')
  await expect(page.getByRole('status')).toContainText('The server confirmed an audit receipt')
  await page.getByRole('button', { name: 'Verify receipt' }).click()
  await expect(page.getByText('Receipt confirmed by the server.')).toBeVisible()
  await capture(page, info.outputPath('attachment-with-receipt.png'))
})

test('custodian sees requester identity, sends review decision and separately grants download', async ({ page }) => {
  await seedCsrfCookie(page, origin)
  const pending = { ...access, status: 'Submitted', download_allowed: false, decision_audit_reference: null }
  let confirmed = false
  await page.route(api + '/auth/me', route => route.fulfill({ json: { ...user, role: 'custodian' } }))
  await page.route(api + '/datasets', route => route.fulfill({ json: [dataset] }))
  await page.route(api + '/projects/p', route => route.fulfill({ json: project }))
  await page.route(api + '/access-requests', route => route.fulfill({ json: [confirmed ? access : pending] }))
  await page.route(api + '/access-requests/a', route => route.fulfill({ json: confirmed ? access : pending }))
  await page.route(api + '/custodian/access-requests/a/history?*', route => route.fulfill({
    json: { items: [], total: 0, page: 1, pageSize: 10 },
  }))
  await page.route(api + '/access-requests/a/review', async route => {
    expect(route.request().method()).toBe('POST')
    await assertCsrfRequest(route.request())
    expect(route.request().postDataJSON()).toEqual({ decision: 'approve', download_allowed: true })
    confirmed = true
    return route.fulfill({ json: { access_request: access, transfer_receipt: null } })
  })
  await page.goto(origin + '/custodian/requests/a')
  await expect(page.getByText('Researcher QA')).toBeVisible()
  await expect(page.getByText('Submitted', { exact: true })).toBeVisible()
  await page.getByLabel('Allow governed download').check()
  await page.getByRole('button', { name: 'Save dataset decision' }).click()
  await expect(page.getByText('Download grant')).toBeVisible()
  expect(confirmed).toBe(true)
})
