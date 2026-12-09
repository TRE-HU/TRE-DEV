import { createClient, invalidResponse } from './client'
import type { Application, Profile } from './accounts'
import type { ActivityEvent, Receipt } from './audit'
import type { ApiConfig } from './config'
import { checks, pageOf, record } from './decoders'
import { accessRequest, accessRequestReview, boolean, coordinatorDataset, count, dictionaryField, disclosure, discoveryDetail, finite, items, object, project, session, string } from './fastapi-models'
import { readDownload } from './http'
import { ApiError, type DataUseTerms, type ExportRequest, type Dataset, type Page, type Request, type Row, type TreApi, type View, type ViewInput } from './types'

const id = encodeURIComponent
const datasetPath = (dataset: string) => '/datasets/' + id(dataset)
const coordinatorDatasetPath = (dataset: string) => '/coordinator/datasets/' + id(dataset)
const projectPath = (projectId: string) => '/projects/' + id(projectId)
const accountPath = (applicationId: string) => '/account-applications/' + id(applicationId)
const blocked = (feature: string) => async (): Promise<never> => {
  throw new ApiError(501, feature + ' is unavailable until the backend provides a compatible service.')
}
function scoped<T>(value: T, correct: boolean): T {
  if (!correct) throw invalidResponse()
  return value
}
const relationship = (requests: Request[], dataset: string) => requests.find(item => item.datasetId === dataset)

const datasetPathIn = (projectId: string, dataset: string) => '/projects/' + id(projectId) + '/datasets/' + id(dataset)
function dataUseTerms(value: Record<string, unknown>): DataUseTerms {
  return { required: boolean(value.required), version: string(value.terms_version), terms: string(value.terms), accepted: boolean(value.accepted),
    acceptedAt: typeof value.accepted_at === 'string' ? value.accepted_at : undefined }
}
function exportRequest(value: unknown): ExportRequest {
  const v = object(value)
  const opt = (x: unknown) => typeof x === 'string' && x ? x : undefined
  return { exportId: string(v.export_id), projectId: string(v.project_id), datasetId: string(v.dataset_id), viewId: opt(v.view_id),
    requestedBy: string(v.requested_by), justification: string(v.justification), format: string(v.export_format), status: string(v.status),
    reviewedBy: opt(v.reviewed_by), reason: opt(v.decision_reason), decidedAt: opt(v.decided_at), downloadCount: count(v.download_count), createdAt: string(v.created_at) }
}
export function createFastApi(config: ApiConfig): TreApi {
  const { json, request } = createClient(config)
  async function read<T>(path: string, decode: (value: unknown) => T, signal?: AbortSignal) {
    return decode(await json<unknown>(path, record, 'GET', undefined, signal))
  }
  async function list<T>(path: string, decode: (value: unknown) => T, signal?: AbortSignal) {
    return items(await json<unknown>(path, Array.isArray, 'GET', undefined, signal), decode)
  }
  async function write<T>(path: string, body: unknown, decode: (value: unknown) => T, signal?: AbortSignal) {
    return decode(await json<unknown>(path, record, 'POST', body, signal))
  }
  const current = (signal?: AbortSignal) => read('/auth/me', session, signal)
  const catalogue = (signal?: AbortSignal) => list('/datasets', disclosure, signal)
  async function catalogueItem(dataset: string, signal?: AbortSignal) {
    const item = (await catalogue(signal)).find(item => item.datasetId === dataset)
    if (!item) throw new ApiError(404, 'Dataset unavailable.')
    return item
  }
  async function projectRequests(projectId: string, signal?: AbortSignal) {
    const items = await list('/access-requests?' + new URLSearchParams({ project_id: projectId }), accessRequest, signal)
    return scoped(items, items.every(item => item.projectId === projectId))
  }
  async function metadata(projectId: string, dataset: string, signal?: AbortSignal): Promise<Dataset> {
    const [item, requests] = await Promise.all([catalogueItem(dataset, signal), projectRequests(projectId, signal)])
    return { ...item, accessStatus: relationship(requests, dataset)?.status ?? 'Not requested' }
  }
  async function ownIntake(dataset: string, signal?: AbortSignal) {
    const item = await read(coordinatorDatasetPath(dataset), coordinatorDataset, signal)
    return scoped(item, item.datasetId === dataset)
  }

  const api: TreApi = {
    demo: false,
    capabilities: { chartGrouping: false, directDownloadGate: true },
    async signIn() {
      if (!config.login) return blocked('Institutional sign-in')()
      window.location.assign(config.login)
    },
    signOut: () => request('/auth/logout', async () => {}, { method: 'POST' }),
    me: current,
    accounts: {
      apply: input => json<Application>('/account-applications', checks.application, 'POST', input),
      async status(applicationId, signal) {
        const item = await json<Application>(accountPath(applicationId), checks.application, 'GET', undefined, signal)
        return scoped(item, item.applicationId === applicationId)
      },
      resend: applicationId => request(accountPath(applicationId) + '/resend', async () => {}, { method: 'POST' }),
      verify: token => json<Application>('/account/email-verification', checks.application, 'POST', { token }),
      profile: signal => json<Profile>('/account/profile', checks.profile, 'GET', undefined, signal),
      updateProfile: changes => json<Profile>('/account/profile', checks.profile, 'PATCH', changes),
      resolveInvitation: invitation => json<{ eligible: boolean }>('/account/invitations/check', checks.invitation, 'POST', { invitation }),
    },
    audit: {
      async list(scope, query, signal) {
        const path = scope.kind === 'dataset' ? coordinatorDatasetPath(scope.id) + '/activity'
          : scope.kind === 'request' ? '/custodian/access-requests/' + id(scope.id) + '/history'
            : scope.kind === 'project' ? projectPath(scope.id) + '/activity'
              : scope.kind === 'downloads' ? '/me/download-history' : '/me/activity'
        const params = new URLSearchParams({
          page: String(query.page), pageSize: String(query.pageSize), q: query.search, action: query.action,
        })
        const result = await json<Page<ActivityEvent>>(path + '?' + params, pageOf(checks.activity), 'GET', undefined, signal)
        return scoped(result, result.page === query.page && result.pageSize <= query.pageSize && result.items.length <= result.pageSize)
      },
      verify: reference => json<Receipt>('/audit-receipts/' + id(reference), checks.receipt),
    },
    workflows: {
      async upload(input, signal) {
        const form = new FormData()
        form.set('file', input.file)
        form.set('title', input.title)
        if (input.description) form.set('description', input.description)
        form.set('site', input.sourceInstitution ?? '')
        return write('/datasets/upload', form, coordinatorDataset, signal)
      },
      datasets: signal => list('/coordinator/datasets', value => coordinatorDataset(value, false), signal),
      intake: ownIntake,
      async saveTerm(dataset, term, definition) {
        const result = await write(datasetPath(dataset) + '/local-terms', { term, definition }, object)
        scoped(result, result.dataset_id === dataset)
        return ownIntake(dataset)
      },
      async importTerms(dataset, file) {
        const form = new FormData()
        form.set('file', file)
        await json<unknown>(datasetPath(dataset) + '/local-terms/import', Array.isArray, 'POST', form)
        return ownIntake(dataset)
      },
      async saveAnswers(dataset, answers) {
        const payload = answers.map(row => ({
          value: row.value,
          columns: row.columns,
          total: row.total,
          language: row.language ?? null,
          suggestion: row.suggestion ?? null,
          suggested_by: row.suggestedBy ?? null,
          online_text: row.onlineText ?? null,
          answer: row.answer ?? null,
          decided_by: row.decidedBy ?? null,
        }))
        const result = await write(datasetPath(dataset) + '/answer-translations', { items: payload }, object)
        scoped(result, result.dataset_id === dataset)
        return ownIntake(dataset)
      },
      async translateAnswer(dataset, value, language) {
        const result = await write(datasetPath(dataset) + '/answer-translations/suggest', { value, language }, object)
        return string(result.translated_text)
      },
      async updateField(dataset, field, change) {
        const body: Record<string, unknown> = {}
        if (change.label !== undefined) body.label = change.label
        if (change.acceptedTranslation !== undefined) body.accepted_translation = change.acceptedTranslation
        if (change.translationAccepted !== undefined) body.translation_accepted = change.translationAccepted
        if (change.isIdentifier !== undefined) body.is_identifier = change.isIdentifier
        if (change.reason !== undefined) body.reason = change.reason
        await json<unknown>(datasetPath(dataset) + '/dictionary/' + encodeURIComponent(field), record, 'PATCH', body)
        return ownIntake(dataset)
      },
      async prepare(dataset) {
        const result = await write(datasetPath(dataset) + '/prepare', undefined, object)
        scoped(result, result.dataset_id === dataset && result.is_prepared === true)
        return ownIntake(dataset)
      },
      async process(dataset) {
        const result = await write(datasetPath(dataset) + '/process', {}, coordinatorDataset)
        return scoped(result, result.datasetId === dataset)
      },
      async reviewQueue(signal) {
        const [rawRequests, datasets] = await Promise.all([list('/access-requests', object, signal), catalogue(signal)])
        const titles = new Map(datasets.map(dataset => [dataset.datasetId, dataset.title]))
        return rawRequests.map(raw => {
          const req = accessRequest(raw)
          return accessRequestReview(raw, titles.get(req.datasetId))
        })
      },
      async review(requestId, signal) {
        const raw = await read('/access-requests/' + id(requestId), object, signal)
        const item = accessRequest(raw)
        if (item.requestId !== requestId) throw new ApiError(404, 'This access request is unavailable.')
        if (typeof raw.dataset_title === 'string' && typeof raw.project_title === 'string') return accessRequestReview(raw)
        const [dataset, ownerProject] = await Promise.all([
          catalogueItem(item.datasetId, signal), read(projectPath(item.projectId), project, signal),
        ])
        return accessRequestReview(raw, dataset.title, scoped(ownerProject, ownerProject.projectId === item.projectId).title)
      },
      async decide(requestId, decision, reason, downloadAllowed, approvedUntil) {
        const result = await write('/access-requests/' + id(requestId) + '/review', {
          decision: decision === 'Approved' ? 'approve' : 'deny', reason,
          download_allowed: decision === 'Approved' && downloadAllowed === true,
          ...(decision === 'Approved' && approvedUntil ? { approved_until: approvedUntil } : {}),
        }, object)
        const review = accessRequestReview(result.access_request)
        return scoped(review, review.requestId === requestId && review.status === decision)
      },
    },
    airlock: {
      async list(query, signal) {
        const params = new URLSearchParams()
        if (query.projectId) params.set('project_id', query.projectId)
        if (query.status) params.set('status', query.status)
        return list('/airlock/exports' + (params.size ? '?' + params : ''), exportRequest, signal)
      },
      create: (projectId, dataset, justification) => write(projectPath(projectId) + '/airlock/exports',
        { dataset_id: dataset, justification, export_format: 'csv' }, exportRequest),
      async preview(exportId, signal) {
        const v = await read('/airlock/exports/' + id(exportId) + '/preview', object, signal)
        const columns = Array.isArray(v.columns) ? v.columns.map(String) : []
        const rows = Array.isArray(v.rows) ? v.rows.map(row => Object.fromEntries(Object.entries(object(row)).map(([k, c]) => [k, String(c ?? '')]))) : []
        return { exportId: string(v.export_id), projectId: string(v.project_id), datasetId: string(v.dataset_id), format: string(v.export_format),
          columns, totalRows: count(v.total_rows), minCohortSize: count(v.min_cohort_size), belowMinCohort: boolean(v.below_min_cohort),
          rowsShown: count(v.rows_shown), rows }
      },
      async review(exportId, decision, reason) {
        const result = await write('/airlock/exports/' + id(exportId) + '/review', { decision, reason: reason || null }, object)
        return exportRequest(result.export_request)
      },
      download: (exportId, signal) => request('/airlock/exports/' + id(exportId) + '/download', readDownload, { accept: '*/*', signal }),
    },
    dataUse: {
      async get(projectId, dataset, signal) { return dataUseTerms(await read(datasetPathIn(projectId, dataset) + '/data-use-agreement', object, signal)) },
      async accept(projectId, dataset, version) { return dataUseTerms(await write(datasetPathIn(projectId, dataset) + '/data-use-agreement', { terms_version: version }, object)) },
    },
    projects: signal => list('/projects', project, signal),
    createProject: (title, description) => write('/projects', { title, description }, project),
    async discoverPage(query, signal) {
      const params = new URLSearchParams()
      if (query.q) params.set('q', query.q)
      if (query.sourceInstitution) params.set('site', query.sourceInstitution)
      if (query.readiness) params.set('status', query.readiness)
      const result = await list('/datasets' + (params.size ? '?' + params : ''), disclosure, signal)
      const matching = result.filter(item => !query.fileType || item.fileType === query.fileType)
        .sort((a, b) => query.sort === 'title' ? a.title.localeCompare(b.title) : (b.createdAt ?? '').localeCompare(a.createdAt ?? ''))
      return { items: matching.slice((query.page - 1) * query.pageSize, query.page * query.pageSize),
        total: matching.length, page: query.page, pageSize: query.pageSize,
        facets: { institutions: result.flatMap(item => item.sourceInstitution ?? []), fileTypes: result.flatMap(item => item.fileType ?? []),
          readiness: result.map(item => item.readiness) } }
    },
    async discoveryMetadata(dataset, signal) {
      const item = await read(datasetPath(dataset), discoveryDetail, signal)
      return scoped(item, item.datasetId === dataset)
    },
    async datasets(projectId, signal) {
      const [datasets, requests] = await Promise.all([catalogue(signal), projectRequests(projectId, signal)])
      return datasets.flatMap(item => {
        const match = relationship(requests, item.datasetId)
        return match ? [{ ...item, accessStatus: match.status }] : []
      })
    },
    metadata,
    async dictionary(projectId, dataset, signal) {
      const result = await read(projectPath(projectId) + datasetPath(dataset) + '/dictionary', object, signal)
      scoped(result, result.project_id === projectId && result.dataset_id === dataset)
      return items(result.fields, dictionaryField).filter(field => !field.isIdentifier)
    },
    requests: projectRequests,
    async requestAccess(projectId, datasetId, purpose, benefit) {
      const item = await write('/access-requests', { project_id: projectId, dataset_id: datasetId, purpose, benefit }, accessRequest)
      return scoped(item, item.projectId === projectId && item.datasetId === datasetId)
    },
    notifications: signal => list('/auth/notifications', value => {
      const item = object(value)
      return { id: string(item.notification_id), message: string(item.message), createdAt: string(item.created_at) }
    }, signal),
    createView: (projectId, dataset, input, signal) => createAuthoritativeView(projectId, dataset, input, signal),
    async rows(view, page, size, signal) {
      if (view.preview && view.preview.page === page && view.preview.pageSize === size) return view.preview
      const params = new URLSearchParams({ page: String(page), pageSize: String(size) })
      const result = await read(projectPath(view.projectId) + '/views/' + id(view.viewId) + '/rows?' + params, object, signal)
      const suppressed = boolean(result.suppressed)
      const rows = decodeRows(result.items, view.selectedColumns)
      if (rows.length > size || (suppressed && rows.length)) throw invalidResponse()
      return {
        items: rows,
        total: suppressed ? 0 : count(result.total),
        page: count(result.page),
        pageSize: count(result.pageSize),
        suppressed,
      }
    },
    async chart(view, input, signal) {
      if (input.groupField) throw new ApiError(422, 'The analysis service does not support a separate grouping field.')
      const result = await write(projectPath(view.projectId) + '/views/' + id(view.viewId) + '/charts', {
        chart_type: input.type.toLowerCase(), title: input.title, x_field: input.xField,
        y_field: input.type === 'Scatter' || input.aggregation !== 'count' ? input.yField : undefined,
        aggregation: input.aggregation === 'mean' ? 'avg' : input.aggregation,
      }, object, signal)
      const spec = object(result.spec)
      scoped(spec, spec.project_id === view.projectId && spec.view_id === view.viewId)
      const data = object(result.data)
      const points = input.type === 'Scatter'
        ? items(data.points, value => {
          const point = object(value)
          return { x: String(finite(point.x)), y: finite(point.y) }
        })
        : items(data.series, value => {
          const bucket = object(value)
          return { x: string(bucket.label), y: finite(bucket.value) }
        })
      return { viewId: view.viewId, matchedCount: view.preview?.total ?? 0, series: points.length ? [{ name: 'All records', points }] : [] }
    },
    async eligibility(projectId, dataset, signal) {
      const [item, requests] = await Promise.all([catalogueItem(dataset, signal), projectRequests(projectId, signal)])
      const match = relationship(requests, dataset)
      const accessStatus = match?.status ?? 'Not requested'
      const eligible = accessStatus === 'Approved' && match?.downloadAllowed === true && item.readiness === 'AnalysisReady'
      return { eligible, accessStatus, reasonCode: eligible ? undefined : 'An approved download grant and analysis-ready dataset are required' }
    },
    download: (projectId, dataset, signal) => request(projectPath(projectId) + '/datasets/' + id(dataset) + '/download',
      readDownload, { accept: '*/*', signal }),
  }
  return api

  function decodeRows(rawItems: unknown, selectedColumns: string[]): Row[] {
    return items(rawItems, value => {
      const row = object(value)
      return Object.fromEntries(selectedColumns.map(field => [field, row[field] === undefined ? null : string(row[field])]))
    })
  }

  async function createAuthoritativeView(projectId: string, dataset: string, input: ViewInput, signal?: AbortSignal): Promise<View> {
    const rowFilters = input.filters.flatMap(filter => {
      if (filter.value !== undefined) return [{ field: filter.fieldId, op: 'eq', value: filter.value }]
      return [
        ...(filter.min === undefined ? [] : [{ field: filter.fieldId, op: 'gte', value: filter.min }]),
        ...(filter.max === undefined ? [] : [{ field: filter.fieldId, op: 'lte', value: filter.max }]),
      ]
    })
    const result = await write(projectPath(projectId) + '/views', {
      dataset_id: dataset, selected_columns: input.selectedColumns, row_filters: rowFilters,
      limit: 25, offset: 0,
    }, object, signal)
    scoped(result, result.project_id === projectId && result.dataset_id === dataset)
    const suppressed = boolean(result.suppressed)
    const selectedColumns = items(result.selected_columns, string)
    if (selectedColumns.some(field => !input.selectedColumns.includes(field))) throw invalidResponse()
    const rows = decodeRows(result.rows, selectedColumns)
    if (rows.length > 25 || (suppressed && rows.length)) throw invalidResponse()
    return {
      viewId: string(result.view_id), projectId, datasetId: dataset, selectedColumns, filters: input.filters,
      preview: { items: rows, total: suppressed ? 0 : count(result.matched_row_count), page: 1, pageSize: 25, suppressed },
    }
  }
}
