import fixtures from './fixtures.json'
import { aggregate, filterRows, validateChart, validateView } from './analysis'
import { ApiError, type Dataset, type DiscoveryDataset, type Field, type Notice, type Project, type Request, type Role, type Row, type TreApi, type User, type View } from './types'
import { isRole } from '../roles'
import { createMockAccounts } from './mock-accounts'
import { createMockWorkflows } from './mock-workflows'
import { createMockAudit } from './mock-audit'

const date = '2026-11-24'
const personas: Record<Role, User> = {
  Researcher: { userId: 'demo-researcher', displayName: 'Dr. Ezer Kang', role: 'Researcher' },
  Coordinator: { userId: 'demo-coordinator', displayName: 'Dr. Amina Kamau', role: 'Coordinator' },
  Custodian: { userId: 'demo-custodian', displayName: 'Daniel Okoro', role: 'Custodian' },
}
const projectsSeed: Project[] = [
  { projectId: 'outcomes', title: 'Clinical outcomes study', description: 'Explore approved baseline measures and visit trends.', createdAt: date, ownerId: personas.Researcher.userId },
  { projectId: 'methods', title: 'Research methods review', description: 'Review candidate datasets for a comparative study.', createdAt: '2026-11-25', ownerId: personas.Researcher.userId },
]
const datasetsSeed: Omit<Dataset, 'accessStatus'>[] = [
  {
    datasetId: 'baseline', title: 'Kisumu HIV & Mental Health Baseline',
    description: 'Synthetic baseline study with clinical measures and a translated PHQ-9 questionnaire.',
    sourceInstitution: 'Kisumu study site (simulated)', contributor: 'Clinical research team (simulated)',
    fileType: 'CSV', createdAt: date, readiness: 'AnalysisReady', version: '1.0',
    restrictions: 'Synthetic study data. Access and download are scoped to an approved research project.',
    localTerms: [{ term: 'LDL', definition: 'Lower than detectable limit.' }],
  },
  {
    datasetId: 'survey', title: 'Regional Health Services Survey',
    description: 'Synthetic regional survey summaries across study years.',
    sourceInstitution: 'Regional survey programme (simulated)', fileType: 'CSV', createdAt: '2026-11-25',
    readiness: 'AnalysisReady', version: '1.0',
  },
  {
    datasetId: 'follow-up', title: 'Clinical Follow-up Study',
    description: 'Synthetic follow-up study currently being prepared for analysis.',
    sourceInstitution: 'Clinical study site (simulated)', fileType: 'CSV', createdAt: '2026-11-26',
    readiness: 'Processing',
  },
  {
    datasetId: 'pilot', title: 'Research Methods Pilot',
    description: 'Synthetic pilot catalogue entry with a decision on file.',
    sourceInstitution: 'Research methods group (simulated)', fileType: 'CSV', createdAt: '2026-11-27',
    readiness: 'AnalysisReady',
  },
]
const requestsSeed: Request[] = [
  { requestId: 'demo-approved', projectId: 'outcomes', datasetId: 'baseline', purpose: 'Review clinical outcomes.', benefit: 'Inform follow-up research.', status: 'Approved', decidedAt: date },
  { requestId: 'demo-pending', projectId: 'methods', datasetId: 'baseline', purpose: 'Compare study methods.', benefit: 'Improve research planning.', status: 'InReview' },
  { requestId: 'demo-denied', projectId: 'outcomes', datasetId: 'pilot', purpose: 'Review the pilot.', benefit: 'Inform research planning.', status: 'Denied', visibleReason: 'The proposed use was outside the approved study scope.', decidedAt: date },
]
const initialNotice = { id: 'decision', message: 'Simulated approval for the Kisumu baseline in Clinical outcomes study.', createdAt: date }

export function createMockApi(): TreApi {
  const settings = new URLSearchParams(window.location.search)
  const storedRole = sessionStorage.getItem('tre-demo-session')
  let role = storedRole === 'researcher' ? 'Researcher' : isRole(storedRole) ? storedRole : undefined
  let onboarded: User | undefined
  const currentUser = () => onboarded ?? (role ? personas[role] : undefined)
  const accounts = createMockAccounts(currentUser, user => {
    onboarded = user
    role = user.role
    sessionStorage.removeItem('tre-demo-session')
  })
  const clean = settings.get('scenario') === 'clean'
  const projects = clean ? [] : [...projectsSeed]
  const requests = clean ? [] : [...requestsSeed]
  const notices: (Notice & { userId: string })[] = clean ? [] : [{ ...initialNotice, userId: personas.Researcher.userId }]
  const published = new Map<string, { metadata: DiscoveryDataset; fields: Field[]; rows: Row[] }>()
  const people = new Map(Object.values(personas).map(user => [user.userId, user]))
  const views = new Map<string, View>()
  const assignedDatasets = new Set(datasetsSeed.map(item => item.datasetId))
  let count = 0
  let failed = false

  function signIn(roleToSimulate: Role) {
    onboarded = undefined
    role = roleToSimulate
    sessionStorage.setItem('tre-demo-session', role)
  }

  async function wait(operation?: string, requiredRole: Role | null = 'Researcher') {
    const delay = settings.get('scenario') === 'slow' ? 700 : 110
    await new Promise(resolve => setTimeout(resolve, delay))
    if (settings.get('scenario') === 'session-expired' && operation === 'rows') {
      role = undefined
      onboarded = undefined
      sessionStorage.removeItem('tre-demo-session')
    }
    if (!role) throw new ApiError(401, 'Your session has expired. Sign in to continue.')
    if (requiredRole && role !== requiredRole) throw new ApiError(403, 'This operation is unavailable for the simulated role.')
    if (settings.get('scenario') === 'rows-denied' && operation === 'rows') {
      throw new ApiError(403, 'Access to this analysis view was denied.')
    }
    if (settings.get('scenario') === 'download-denied' && operation === 'download') {
      throw new ApiError(403, 'Download approval is unavailable. No file was issued.')
    }
    if (!failed && settings.get('scenario') === 'rows-error' && operation === 'rows') {
      failed = true
      throw new ApiError(503, 'The analysis service could not load rows. Try again.')
    }
    return role
  }

  function project(id: string) {
    if (!projects.some(item => item.projectId === id && item.ownerId === currentUser()?.userId)) throw new ApiError(404, 'Project unavailable.')
  }

  function dataset(p: string, d: string): Dataset {
    project(p)
    const item = discovery(d)
    const accessStatus = requests.filter(request => request.projectId === p && request.datasetId === d).at(-1)?.status ?? 'Not requested'
    return { ...item, accessStatus }
  }

  function discovery(id: string): DiscoveryDataset {
    const item = published.get(id)?.metadata ?? datasetsSeed.find(entry => entry.datasetId === id)
    if (!item) throw new ApiError(404, 'Dataset unavailable.')
    return item
  }

  function fixture(d: string) {
    const uploaded = published.get(d)
    if (uploaded) return uploaded
    if (d === 'pilot') return {
      fields: [{ fieldId: 'sample_size', label: 'Synthetic sample size', dataType: 'number' }] satisfies Field[],
      rows: [{ sample_size: 12 }, { sample_size: 18 }] satisfies Row[],
    }
    const data = d === 'baseline' ? fixtures.baseline : d === 'survey' ? fixtures.survey : undefined
    if (!data) throw new ApiError(404, 'The prepared analysis source is unavailable.')
    return data as { fields: Field[]; rows: Row[] }
  }

  function authorized(p: string, d: string) {
    const item = dataset(p, d)
    if (item.accessStatus !== 'Approved') throw new ApiError(403, 'Project-scoped approval is required.')
    if (item.readiness !== 'AnalysisReady') throw new ApiError(409, 'This dataset is still being prepared.')
    return fixture(d)
  }

  function viewData(reference: View) {
    const { fields, rows } = authorized(reference.projectId, reference.datasetId)
    const view = views.get(reference.viewId)
    if (!view || view.projectId !== reference.projectId || view.datasetId !== reference.datasetId) {
      throw new ApiError(404, 'This analysis view is unavailable.')
    }
    return { view, fields, rows: filterRows(rows, view.filters) }
  }

  const audit = createMockAudit()
  const workflows = createMockWorkflows({
      waitFor: async role => { await wait(undefined, role); return currentUser()!.userId },
      requests, projectTitle: id => projects.find(item => item.projectId === id)?.title ?? id,
      datasetTitle: id => discovery(id).title,
      canReview: (userId, item) => userId === personas.Custodian.userId && assignedDatasets.has(item.datasetId),
      requesterName: id => people.get(projects.find(project => project.projectId === id)?.ownerId ?? '')?.displayName ?? 'Researcher',
      processingFails: settings.get('scenario') === 'processing-error',
      uploadConflict: settings.get('scenario') === 'upload-conflict',
      publish: (item, fields, rows) => {
        assignedDatasets.add(item.datasetId)
        published.set(item.datasetId, { fields, rows, metadata: {
          datasetId: item.datasetId, title: item.title ?? item.filename, description: item.description ?? '',
          sourceInstitution: item.sourceInstitution, fileType: 'CSV', createdAt: item.provenance?.uploadedAt,
          readiness: 'AnalysisReady', version: item.provenance?.version, localTerms: item.localTerms,
          contributor: currentUser()?.displayName,
          restrictions: 'Synthetic demo dataset. Project-specific approval is required.',
        } })
      },
      activity: (action, resource, detail) => audit.record(currentUser()!, action, resource, detail),
      decided: (item, decision) => {
        const actor = currentUser()!
        const title = discovery(item.datasetId).title
        const owner = projects.find(project => project.projectId === item.projectId)?.ownerId
        const event = audit.record(actor, 'Access decision', title, {
          requestId: item.requestId, projectId: item.projectId, subjectId: owner,
          previousState: item.status, newState: decision, outcome: decision,
        })
        if (owner) notices.push({ id: item.requestId, userId: owner,
          message: 'Simulated ' + decision.toLowerCase() + ' decision for ' + title + '.', createdAt: event.at })
        return { at: event.at, actor: actor.displayName }
      },
  })
  return {
    demo: true,
    accounts,
    workflows,
    audit: {
      async list(scope, query) {
        await wait(undefined, scope.kind === 'dataset' ? 'Coordinator' : scope.kind === 'request' ? 'Custodian' : 'Researcher')
        if (settings.get('scenario') === 'activity-error') throw new ApiError(503, 'The activity service is unavailable.')
        if (scope.kind === 'dataset') {
          await workflows.intake(scope.id)
          return audit.page(query, event => event.datasetId === scope.id)
        }
        if (scope.kind === 'request') {
          await workflows.review(scope.id)
          return audit.page(query, event => event.requestId === scope.id)
        }
        if (scope.kind === 'project') {
          project(scope.id)
          return audit.page(query, event => event.projectId === scope.id)
        }
        const userId = currentUser()!.userId
        return audit.page(query, event => (event.userId === userId || event.subjectId === userId)
          && (scope.kind !== 'downloads' || event.action === 'Governed download'))
      },
      async verify() { throw new ApiError(404, 'The demo does not issue audit receipts.') },
    },
    async signIn() { signIn('Researcher') },
    async signInDemo(role) { signIn(role) },
    resetDemo() {
      sessionStorage.removeItem('tre-demo-session')
      window.location.assign('/?scenario=clean')
    },
    async signOut() {
      role = undefined
      onboarded = undefined
      sessionStorage.removeItem('tre-demo-session')
      views.clear()
    },
    async me() { await wait(undefined, null); return currentUser()! },
    async projects() { await wait(); return projects.filter(project => project.ownerId === currentUser()?.userId) },
    async createProject(title, description) {
      await wait()
      const name = title.trim()
      if (!name) throw new ApiError(422, 'Enter a project name.')
      const user = currentUser()!
      people.set(user.userId, user)
      const item = { projectId: 'demo-project-' + ++count, title: name, description, createdAt: date, ownerId: user.userId }
      projects.push(item)
      audit.record(user, 'Project created', name, { projectId: item.projectId })
      return item
    },
    async discover() { await wait(); return [...datasetsSeed, ...Array.from(published.values(), entry => entry.metadata)] },
    async discoveryMetadata(id) {
      await wait()
      const item = discovery(id)
      const fields = item.readiness === 'AnalysisReady' ? fixture(id).fields : []
      return { ...item, dictionary: fields.filter(field => !field.isIdentifier) }
    },
    async datasets(p) {
      await wait()
      project(p)
      const ids = new Set(requests.filter(item => item.projectId === p).map(item => item.datasetId))
      return [...ids].map(id => dataset(p, id))
    },
    async metadata(p, d) { await wait(); return dataset(p, d) },
    async dictionary(p, d) {
      await wait()
      return dataset(p, d).readiness === 'AnalysisReady' ? fixture(d).fields.filter(field => !field.isIdentifier) : []
    },
    async requests(p) { await wait(); project(p); return requests.filter(item => item.projectId === p) },
    async requestAccess(p, d, purpose, benefit) {
      await wait()
      const item = dataset(p, d)
      if (!purpose.trim() || !benefit.trim()) throw new ApiError(422, 'Enter research purpose and expected benefit.')
      if (!['Not requested', 'Denied'].includes(item.accessStatus)) throw new ApiError(409, 'A request already exists for this dataset.')
      const requestId = 'demo-request-' + ++count
      const requester = currentUser()!
      const submitted = audit.record(requester, 'Access requested', item.title, { requestId, projectId: p, newState: 'Submitted' })
      const request: Request = { requestId, projectId: p, datasetId: d, purpose, benefit, status: 'Submitted', submittedAt: submitted.at }
      requests.push(request)
      return request
    },
    async notifications() {
      await wait()
      return notices.filter(notice => notice.userId === currentUser()?.userId).map(({ id, message, createdAt }) => ({ id, message, createdAt })).reverse()
    },
    async createView(p, d, input) {
      await wait()
      validateView(authorized(p, d).fields, input)
      const view = { ...structuredClone(input), viewId: 'AV-' + String(++count).padStart(3, '0'), projectId: p, datasetId: d }
      views.set(view.viewId, view)
      audit.record(currentUser()!, 'Dataset explored', dataset(p, d).title, { projectId: p })
      return view
    },
    async rows(reference, page, pageSize) {
      await wait('rows')
      const { view, rows } = viewData(reference)
      const items = rows.slice((page - 1) * pageSize, page * pageSize).map(row =>
        Object.fromEntries(view.selectedColumns.map(id => [id, row[id] ?? null])),
      )
      return { page, pageSize, total: rows.length, items }
    },
    async chart(reference, input) {
      await wait()
      const { view, fields, rows } = viewData(reference)
      validateChart(fields, view.selectedColumns, input)
      const result = aggregate(rows, view.viewId, input)
      audit.record(currentUser()!, 'Chart created', dataset(view.projectId, view.datasetId).title, { projectId: view.projectId })
      return result
    },
    async eligibility(p, d) {
      await wait()
      const { accessStatus, readiness } = dataset(p, d)
      return { accessStatus, eligible: accessStatus === 'Approved' && readiness === 'AnalysisReady',
        reasonCode: accessStatus !== 'Approved' ? 'Approval required' : readiness !== 'AnalysisReady' ? 'Dataset is not analysis-ready' : undefined }
    },
    async download(p, d) {
      await wait('download')
      const { rows } = authorized(p, d)
      audit.record(currentUser()!, 'Governed download', dataset(p, d).title, { projectId: p, outcome: 'Simulated authorization' })
      return { simulated: true, simulatedRowCount: rows.length }
    },
  }
}
