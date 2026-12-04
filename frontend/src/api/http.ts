import { ApiError, type Chart, type Dataset, type DiscoveryDataset, type DiscoveryPage, type Eligibility, type Field, type Notice, type Page, type Project, type Request, type Row, type Session, type TreApi, type View } from './types'
import type { Application, Profile } from './accounts'
import type { Intake, Review } from './workflows'
import type { ActivityEvent, Receipt } from './audit'
import type { ApiConfig } from './config'
import { createClient, invalidResponse } from './client'
import { checks, pageOf, validReference } from './decoders'

const projectPath = (project: string) => '/projects/' + encodeURIComponent(project)
const datasetPath = (project: string, dataset: string) => projectPath(project) + '/datasets/' + encodeURIComponent(dataset)
const viewPath = (view: View) => datasetPath(view.projectId, view.datasetId) + '/analysis-views/' + encodeURIComponent(view.viewId)
const intakePath = (id: string) => '/coordinator/datasets/' + encodeURIComponent(id)
const reviewPath = (id: string) => '/custodian/access-requests/' + encodeURIComponent(id)
const accountPath = (id: string) => '/account-applications/' + encodeURIComponent(id)

function assertScope<T>(value: T, matches: boolean) {
  if (!matches) throw invalidResponse()
  return value
}

function filename(disposition: string) {
  const extended = /(?:^|;)\s*filename\*=UTF-8''([^;]+)/i.exec(disposition)?.[1]
  const name = /(?:^|;)\s*filename\s*=\s*(?:"((?:[^"\\]|\\.)*)"|([^;]+))/i.exec(disposition)
  let candidate = name?.[1]?.replace(/\\(["\\])/g, '$1') ?? name?.[2]?.trim()
  if (extended) {
    try { candidate = decodeURIComponent(extended.trim()) } catch { /* Fall back to the basic filename. */ }
  }
  const safe = candidate?.split(/[\\/]/).at(-1)?.replace(/[\u0000-\u001f\u007f<>:"|?*]/g, '').trim()
  return safe && safe !== '.' && safe !== '..' ? safe.slice(0, 180) : undefined
}

export async function readDownload(response: Response) {
  const disposition = response.headers.get('Content-Disposition')
  if (!disposition || !/^attachment\s*(?:;|$)/i.test(disposition)) throw new ApiError(502, 'The service did not return a download.')
  const audit = response.headers.get('X-Audit-Receipt')
  return { blob: await response.blob(), filename: filename(disposition), auditReceipt: validReference(audit) ? audit : undefined }
}

export function createHttpApi(config: ApiConfig): TreApi {
  const { json, request } = createClient(config)
  async function paged<T>(path: string, check: (value: unknown) => boolean, page: number, pageSize: number, signal?: AbortSignal) {
    const result = await json<Page<T>>(path, pageOf(check), 'GET', undefined, signal)
    return assertScope(result, result.page === page && result.pageSize <= pageSize && result.items.length <= result.pageSize)
  }
  async function list<T>(path: string, check: (value: unknown) => boolean, signal?: AbortSignal) {
    const first = await paged<T>(path + '?page=1&pageSize=50', check, 1, 50, signal)
    const items = [...first.items]
    for (let page = 2; items.length < first.total && page <= Math.ceil(first.total / first.pageSize); page++) {
      const result = await paged<T>(path + '?page=' + page + '&pageSize=' + first.pageSize, check, page, first.pageSize, signal)
      if (!result.items.length) break
      items.push(...result.items)
    }
    return items
  }

  return {
    demo: false,
    audit: {
      list: (scope, query, signal) => {
        const path = scope.kind === 'dataset' ? intakePath(scope.id) + '/activity'
          : scope.kind === 'request' ? reviewPath(scope.id) + '/history'
            : scope.kind === 'project' ? projectPath(scope.id) + '/activity'
              : scope.kind === 'downloads' ? '/me/download-history' : '/me/activity'
        const params = new URLSearchParams({ page: String(query.page), pageSize: String(query.pageSize), q: query.search, action: query.action })
        return paged<ActivityEvent>(path + '?' + params, checks.activity, query.page, query.pageSize, signal)
      },
      verify: reference => json<Receipt>('/audit-receipts/' + encodeURIComponent(reference), checks.receipt),
    },
    workflows: {
      upload: ({ file, title, description, sourceInstitution }, signal) => {
        const body = new FormData()
        body.set('file', file)
        body.set('title', title)
        if (description) body.set('description', description)
        if (sourceInstitution) body.set('sourceInstitution', sourceInstitution)
        return json<Intake>('/coordinator/datasets', checks.intake, 'POST', body, signal)
      },
      datasets: signal => list<Intake>('/coordinator/datasets', checks.intake, signal),
      async intake(id, signal) {
        const item = await json<Intake>(intakePath(id), checks.intake, 'GET', undefined, signal)
        return assertScope(item, item.datasetId === id)
      },
      saveTerm: (id, term, definition) => json<Intake>(intakePath(id) + '/local-terms', checks.intake, 'PUT', { term, definition }),
      async prepare(id) {
        const item = await json<Intake>(intakePath(id) + '/prepare', checks.intake, 'POST')
        return assertScope(item, item.datasetId === id)
      },
      reviewQueue: signal => list<Review>('/custodian/access-requests', checks.review, signal),
      async review(id, signal) {
        const item = await json<Review>(reviewPath(id), checks.review, 'GET', undefined, signal)
        return assertScope(item, item.requestId === id)
      },
      async decide(id, decision, reason) {
        const item = await json<Review>('/access-requests/' + encodeURIComponent(id) + '/decision', checks.review, 'POST', { decision, reason })
        return assertScope(item, item.requestId === id && item.status === decision)
      },
    },
    accounts: {
      apply: input => json<Application>('/account-applications', checks.application, 'POST', input),
      async status(id, signal) {
        const item = await json<Application>(accountPath(id), checks.application, 'GET', undefined, signal)
        return assertScope(item, item.applicationId === id)
      },
      resend: id => request(accountPath(id) + '/resend', async () => {}, { method: 'POST' }),
      verify: token => json<Application>('/account/email-verification', checks.application, 'POST', { token }),
      profile: signal => json<Profile>('/account/profile', checks.profile, 'GET', undefined, signal),
      updateProfile: changes => json<Profile>('/account/profile', checks.profile, 'PATCH', changes),
      resolveInvitation: invitation => json<{ eligible: boolean }>('/account/invitations/check', checks.invitation, 'POST', { invitation }),
    },
    async signIn() {
      if (!config.login) throw new ApiError(501, 'Institutional sign-in is unavailable until the deployment team configures the identity-provider entry point.')
      window.location.assign(config.login)
    },
    signOut: () => request('/auth/logout', async () => {}, { method: 'POST' }),
    me: signal => json<Session>('/me', checks.session, 'GET', undefined, signal),
    projects: signal => list<Project>('/projects', checks.project, signal),
    createProject: (title, description) => json<Project>('/projects', checks.project, 'POST', { title, description }),
    async discoverPage(query, signal) {
      const params = new URLSearchParams({ page: String(query.page), pageSize: String(query.pageSize), sort: query.sort })
      for (const [key, value] of Object.entries({ q: query.q, sourceInstitution: query.sourceInstitution, fileType: query.fileType, readiness: query.readiness })) {
        if (value) params.set(key, value)
      }
      const checkPage = pageOf(checks.discovery)
      const result = await json<DiscoveryPage>('/catalogue/datasets?' + params,
        value => checkPage(value) && checks.discoveryPage(value), 'GET', undefined, signal)
      return assertScope(result, result.page === query.page && result.pageSize === query.pageSize && result.items.length <= query.pageSize)
    },
    async discoveryMetadata(dataset, signal) {
      const item = await json<DiscoveryDataset>('/catalogue/datasets/' + encodeURIComponent(dataset), checks.discovery, 'GET', undefined, signal)
      return assertScope({ ...item, dictionary: item.dictionary?.filter(field => !field.isIdentifier) }, item.datasetId === dataset)
    },
    datasets: (project, signal) => list<Dataset>(projectPath(project) + '/datasets', checks.dataset, signal),
    async metadata(project, dataset, signal) {
      const item = await json<Dataset>(datasetPath(project, dataset), checks.dataset, 'GET', undefined, signal)
      return assertScope(item, item.datasetId === dataset)
    },
    async dictionary(project, dataset, signal) {
      const { fields } = await json<{ fields: Field[] }>(datasetPath(project, dataset) + '/dictionary', checks.dictionary, 'GET', undefined, signal)
      return fields.filter(field => !field.isIdentifier)
    },
    async requests(project, signal) {
      const items = await list<Request>(projectPath(project) + '/access-requests', checks.request, signal)
      return assertScope(items, items.every(item => item.projectId === project))
    },
    async requestAccess(project, datasetId, purpose, benefit) {
      const item = await json<Request>(projectPath(project) + '/access-requests', checks.request, 'POST', { datasetId, purpose, benefit })
      return assertScope(item, item.projectId === project && item.datasetId === datasetId)
    },
    notifications: signal => list<Notice>('/notifications', checks.notice, signal),
    async createView(project, dataset, input, signal) {
      const view = await json<View>(datasetPath(project, dataset) + '/analysis-views', checks.view, 'POST', input, signal)
      return assertScope(view, view.projectId === project && view.datasetId === dataset)
    },
    rows: (view, page, size, signal) => paged<Row>(viewPath(view) + '/rows?page=' + page + '&pageSize=' + size, checks.row, page, size, signal),
    async chart(view, input, signal) {
      const result = await json<Chart>(viewPath(view) + '/chart-data', checks.chart, 'POST', input, signal)
      return assertScope(result, result.viewId === view.viewId)
    },
    eligibility: (project, dataset, signal) => json<Eligibility>(datasetPath(project, dataset) + '/download-eligibility', checks.eligibility, 'GET', undefined, signal),
    download: (project, dataset, signal) => request(datasetPath(project, dataset) + '/downloads', readDownload, { method: 'POST', accept: '*/*', signal }),
  }
}
