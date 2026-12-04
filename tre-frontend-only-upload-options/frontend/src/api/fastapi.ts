import { createClient, invalidResponse } from './client'
import type { ApiConfig } from './config'
import { record } from './decoders'
import { accessRequest, boolean, coordinatorDataset, count, dictionaryField, disclosure, finite, items, object, project, session, string } from './fastapi-models'
import { readDownload } from './http'
import { ApiError, type Dataset, type Request, type TreApi, type ViewInput } from './types'
import type { Review } from './workflows'

const id = encodeURIComponent
const datasetPath = (dataset: string) => '/datasets/' + id(dataset)
const projectPath = (projectId: string) => '/projects/' + id(projectId)
const blocked = (feature: string) => async (): Promise<never> => {
  throw new ApiError(501, feature + ' is unavailable until the backend provides a compatible service.')
}
function scoped<T>(value: T, correct: boolean): T {
  if (!correct) throw invalidResponse()
  return value
}
const relationship = (requests: Request[], dataset: string) => requests.find(item => item.datasetId === dataset)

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
    const caller = await current(signal)
    if (caller.role !== 'Coordinator') throw new ApiError(403, 'This operation requires the coordinator workspace.')
    const candidates = await list('/datasets', object, signal)
    if (!candidates.some(item => item.dataset_id === dataset && item.uploaded_by === caller.userId)) {
      throw new ApiError(404, 'This contributed dataset is unavailable.')
    }
    const item = await read(datasetPath(dataset), coordinatorDataset, signal)
    return scoped(item, item.datasetId === dataset)
  }
  function reviewDetails(item: Request, datasetTitle = item.datasetId, projectTitle = item.projectId): Review {
    return { ...item, datasetTitle, projectTitle, requesterName: item.requesterId ?? 'Requester unavailable' }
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
      apply: blocked('Account registration'), status: blocked('Account application status'),
      resend: blocked('Verification email resend'), verify: blocked('Email verification'),
      profile: blocked('Account profile'), updateProfile: blocked('Account profile updates'),
      resolveInvitation: blocked('Invitation verification'),
    },
    audit: { list: blocked('Scoped activity'), verify: blocked('Audit receipt verification') },
    workflows: {
      async upload(input, signal) {
        const form = new FormData()
        form.set('file', input.file)
        form.set('title', input.title)
        if (input.description) form.set('description', input.description)
        form.set('site', input.sourceInstitution ?? '')
        return write('/datasets/upload', form, coordinatorDataset, signal)
      },
      async datasets(signal) {
        const caller = await current(signal)
        if (caller.role !== 'Coordinator') throw new ApiError(403, 'This operation requires the coordinator workspace.')
        return (await list('/datasets', object, signal)).filter(item => item.uploaded_by === caller.userId)
          .map(item => coordinatorDataset(item, false))
      },
      intake: ownIntake,
      async saveTerm(dataset, term, definition) {
        await ownIntake(dataset)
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
      // Option A (saveAnswers, translateAnswer) is demo-only until the backend supports it; see docs/frontend/UPLOAD_OPTIONS.md.
      async prepare(dataset) {
        await ownIntake(dataset)
        const result = await write(datasetPath(dataset) + '/prepare', undefined, object)
        scoped(result, result.dataset_id === dataset && result.is_prepared === true)
        return ownIntake(dataset)
      },
      async process(dataset) {
        await ownIntake(dataset)
        const result = await write(datasetPath(dataset) + '/process', {}, coordinatorDataset)
        return scoped(result, result.datasetId === dataset)
      },
      async reviewQueue(signal) {
        const [requests, datasets] = await Promise.all([list('/access-requests', accessRequest, signal), catalogue(signal)])
        const titles = new Map(datasets.map(dataset => [dataset.datasetId, dataset.title]))
        return requests.map(item => reviewDetails(item, titles.get(item.datasetId)))
      },
      async review(requestId, signal) {
        const item = (await list('/access-requests', accessRequest, signal)).find(item => item.requestId === requestId)
        if (!item) throw new ApiError(404, 'This access request is unavailable.')
        const [dataset, ownerProject] = await Promise.all([
          catalogueItem(item.datasetId, signal), read(projectPath(item.projectId), project, signal),
        ])
        return reviewDetails(item, dataset.title, scoped(ownerProject, ownerProject.projectId === item.projectId).title)
      },
      async decide(requestId, decision, reason, downloadAllowed) {
        const result = await write('/access-requests/' + id(requestId) + '/review', {
          decision: decision === 'Approved' ? 'approve' : 'deny', reason,
          download_allowed: decision === 'Approved' && downloadAllowed === true,
        }, object)
        const item = accessRequest(result.access_request)
        return scoped(reviewDetails(item), item.requestId === requestId && item.status === decision)
      },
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
    discoveryMetadata: catalogueItem,
    async datasets(projectId, signal) {
      const [datasets, requests] = await Promise.all([catalogue(signal), projectRequests(projectId, signal)])
      return datasets.flatMap(item => {
        const match = relationship(requests, item.datasetId)
        return match ? [{ ...item, accessStatus: match.status }] : []
      })
    },
    metadata,
    async dictionary(projectId, dataset, signal) {
      const item = await metadata(projectId, dataset, signal)
      if (item.accessStatus !== 'Approved' || item.readiness !== 'AnalysisReady') return []
      const result = await read(datasetPath(dataset), object, signal)
      scoped(result, result.dataset_id === dataset)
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
    createView: (projectId, dataset, input, signal) => preview(projectId, dataset, input, 1, 25, signal),
    preview,
    rows: async (view, page, size) => {
      const value = view.preview
      if (!value || value.page !== page || value.pageSize !== size) throw invalidResponse()
      return value
    },
    async chart(view, input, signal) {
      if (input.groupField) throw new ApiError(422, 'The analysis service does not support a separate grouping field.')
      const result = await write(projectPath(view.projectId) + '/views/' + id(view.viewId) + '/charts', {
        chart_type: input.type.toLowerCase(), title: input.title, x_field: input.xField,
        y_field: input.aggregation === 'count' ? undefined : input.yField,
        aggregation: input.aggregation === 'mean' ? 'avg' : input.aggregation,
      }, object, signal)
      const spec = object(result.spec)
      scoped(spec, spec.project_id === view.projectId && spec.view_id === view.viewId)
      const data = object(result.data)
      const points = items(data.series, value => {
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

  async function preview(projectId: string, dataset: string, input: ViewInput, page: number, size: number, signal?: AbortSignal) {
    const rowFilters = input.filters.flatMap(filter => {
      if (filter.value !== undefined) return [{ field: filter.fieldId, op: 'eq', value: filter.value }]
      return [
        ...(filter.min === undefined ? [] : [{ field: filter.fieldId, op: 'gte', value: filter.min }]),
        ...(filter.max === undefined ? [] : [{ field: filter.fieldId, op: 'lte', value: filter.max }]),
      ]
    })
    const result = await write(projectPath(projectId) + '/views', {
      dataset_id: dataset, selected_columns: input.selectedColumns, row_filters: rowFilters,
      limit: size, offset: (page - 1) * size,
    }, object, signal)
    scoped(result, result.project_id === projectId && result.dataset_id === dataset)
    const suppressed = boolean(result.suppressed)
    const selectedColumns = items(result.selected_columns, string)
    if (selectedColumns.some(field => !input.selectedColumns.includes(field))) throw invalidResponse()
    const rows = items(result.rows, value => {
      const row = object(value)
      return Object.fromEntries(selectedColumns.map(field => [field, row[field] === undefined ? null : string(row[field])]))
    })
    if (rows.length > size || (suppressed && rows.length)) throw invalidResponse()
    return { viewId: string(result.view_id), projectId, datasetId: dataset, selectedColumns, filters: input.filters,
      preview: { items: rows, total: suppressed ? 0 : count(result.matched_row_count), page, pageSize: size, suppressed } }
  }
}
