import { useCallback, useEffect, useMemo, useState, type FormEvent } from 'react'
import { BarChart3, Columns3, Database, Download, FileText, Filter as FilterIcon, LockKeyhole, Table2 } from 'lucide-react'
import { Link, useSearchParams } from 'react-router-dom'
import { datasetUrl, projectUrl, useScope, useTre } from './app'
import { canExplore, canRequest, Dictionary } from './catalogue'
import { validateView } from './api/analysis'
import { ApiError, type Cell, type Dataset, type Field, type Filter, type Page, type Row, type ViewInput } from './api/types'
import { errorMessage, PageTitle, Pager, State, Status, useResource } from './ui'
import { ChartWorkspace } from './charts'
import { DataUseGate, useDataUse } from './data-use'

export function Analysis() {
  const scope = useScope()
  const { api, projectTitle } = useTre()
  const [params] = useSearchParams()
  const mode = params.get('tab') === 'charts' ? 'charts' : 'explore'
  const path = datasetUrl(scope.projectId, scope.datasetId)
  const I = mode === 'charts' ? BarChart3 : Table2
  const dataUse = useDataUse(scope.projectId, scope.datasetId, !!scope.data && canExplore(scope.data))
  if (dataUse.needed || (dataUse.resource.pending && !dataUse.resource.data && !!scope.data && canExplore(scope.data) && !!api.dataUse)) {
    return <section className="workspace analysis-workspace" data-screen="S-10d">
      <PageTitle title="Explore dataset" icon={<I size={21} />} />
      <DataUseGate project={scope.projectId} dataset={scope.datasetId} resource={dataUse.resource} />
    </section>
  }
  return <section className="workspace analysis-workspace" data-screen={mode === 'charts' ? 'S-11' : 'S-10'}>
    <PageTitle title={mode === 'charts' ? 'Create chart' : 'Explore dataset'} icon={<I size={21} />}>
      {scope.data && canExplore(scope.data) && <><Link className="button" to={path + '/download'}><Download size={15} /> Governed download</Link>
        {mode === 'explore' ? <Link className="button primary" to={path + '/analysis?tab=charts'}><BarChart3 size={15} /> Create chart</Link>
          : <Link className="button" to={path + '/analysis'}><Table2 size={15} /> Back to explore</Link>}</>}
    </PageTitle>
    {!scope.data ? <State loading={scope.pending} error={scope.error} retry={scope.retry} /> :
      <><div className="analysis-context">
        <div className="analysis-scope"><Database size={20} aria-hidden="true" />
          <div className="analysis-identity">
            {projectTitle && <span className="analysis-project">{projectTitle}</span>}
            <strong>{scope.data.title}</strong>
          </div>
        </div>
        <dl className="analysis-governance">
          <div><dt>Readiness</dt><dd><Status value={scope.data.readiness} /></dd></div>
          <div><dt>Project access</dt><dd><Status value={scope.data.accessStatus} /></dd></div>
        </dl>
      </div>
        {canExplore(scope.data) ? <AuthorizedAnalysis key={path} item={scope.data} projectId={scope.projectId} charts={mode === 'charts'} />
          : <div className="panel"><State error={new ApiError(403, scope.data.readiness !== 'AnalysisReady'
            ? 'This dataset is not analysis-ready.' : 'Explore requires approval for this project and dataset.')} />
            <div className="panel-body"><Link to={canRequest(scope.data) ? path + '/request' : projectUrl(scope.projectId) + '/requests'}>
              {canRequest(scope.data) ? 'Request access' : 'View access requests'}</Link></div>
          </div>}</>}
    {(import.meta.env.DEV && api.demo) && <span className="sr-only">Analysis authorization is simulated in demo mode.</span>}
  </section>
}

function SessionError({ error, report }: { error?: unknown; report: (error: unknown) => void }) {
  useEffect(() => { if (error) report(error) }, [error, report])
  return null
}

function AuthorizedAnalysis({ item, projectId, charts }: { item: Dataset; projectId: string; charts: boolean }) {
  const { api, onError } = useTre()
  const load = useCallback((signal: AbortSignal) => api.dictionary(projectId, item.datasetId, signal), [api, projectId, item.datasetId])
  const schema = useResource(load, projectId + ':' + item.datasetId)
  if (schema.pending || schema.error) return <><State loading={schema.pending} error={schema.error} retry={schema.retry} /><SessionError error={schema.error} report={onError} /></>
  if (!schema.data?.length) return <State>No analysis fields are available.</State>
  return <AnalysisEditor item={item} fields={schema.data} projectId={projectId} charts={charts} />
}

function AnalysisEditor({ item, fields, projectId, charts }: { item: Dataset; fields: Field[]; projectId: string; charts: boolean }) {
  const { api, onError } = useTre()
  const [input, setInput] = useState<ViewInput>(() => ({ selectedColumns: fields.map(field => field.fieldId), filters: [] }))
  const [page, setPage] = useState(1)
  const [size, setSize] = useState(25)
  const [open, setOpen] = useState<'columns' | 'filters' | 'dictionary'>()
  const [filterField, setFilterField] = useState('')
  const [min, setMin] = useState('')
  const [max, setMax] = useState('')
  const [value, setValue] = useState('')
  const [validation, setValidation] = useState('')
  const [split, setSplit] = useState(55)
  const [axes, setAxes] = useState<{ xField: string; yField?: string; groupField?: string }>()
  const [scopeFailure, setScopeFailure] = useState<{ viewId: string; error: ApiError }>()
  const filterable = fields.filter(field => field.dataType !== 'text' && field.filterable !== false)
  const chosen = filterable.find(field => field.fieldId === filterField) ?? filterable[0]
  const columns = useMemo(() => fields.filter(field => input.selectedColumns.includes(field.fieldId)), [fields, input.selectedColumns])
  const { preview } = api
  const previewPage = preview ? page : 1
  const previewSize = preview ? size : 25
  const loadView = useCallback((signal: AbortSignal) => preview
    ? preview(projectId, item.datasetId, input, previewPage, previewSize, signal)
    : api.createView(projectId, item.datasetId, input, signal), [api, preview, projectId, item.datasetId, input, previewPage, previewSize])
  const view = useResource(loadView, JSON.stringify([input, previewPage, previewSize]))
  const loadRows = useCallback((signal: AbortSignal) => view.data ? api.rows(view.data, page, size, signal) : Promise.resolve(undefined), [api, view.data, page, size])
  const rows = useResource(loadRows, (view.data?.viewId ?? '') + ':' + page + ':' + size)
  const chartFailure = scopeFailure && scopeFailure.viewId === view.data?.viewId ? scopeFailure.error : undefined
  const failed = view.error ?? rows.error ?? chartFailure
  const forbidden = failed instanceof ApiError && [401, 403, 404, 409].includes(failed.status)
  const onScopeFailure = useCallback((viewId: string, error: ApiError) => setScopeFailure({ viewId, error }), [])

  function update(next: ViewInput) {
    try { validateView(fields, next) }
    catch (error) { setValidation(errorMessage(error)); return false }
    setValidation('')
    setPage(1)
    setAxes(undefined)
    setInput(next)
    return true
  }

  function addFilter(event: FormEvent) {
    event.preventDefault()
    if (!chosen) return
    const next: Filter = { fieldId: chosen.fieldId }
    if (['category', 'boolean'].includes(chosen.dataType)) {
      if (!value) { setValidation('Choose a filter value.'); return }
      next.value = value
    } else {
      if (!min && !max) { setValidation('Enter at least one filter bound.'); return }
      if (min) next.min = chosen.dataType === 'number' ? Number(min) : min
      if (max) next.max = chosen.dataType === 'number' ? Number(max) : max
    }
    if (update({ ...input, filters: [...input.filters.filter(filter => filter.fieldId !== next.fieldId), next] })) {
      setOpen(undefined)
    }
  }

  function toggle(panel: typeof open) { setValidation(''); setOpen(open === panel ? undefined : panel) }
  const clear = () => update({ ...input, filters: [] })
  const filtersLabel = view.data && rows.data && !failed ? 'Applied filters' : 'Requested filters'
  const browse = <section className="panel analysis-pane" aria-labelledby="analysis-table-heading">
    <header className="analysis-pane-heading">
      <h2 id="analysis-table-heading"><Table2 size={16} aria-hidden="true" /> Analysis data</h2>
      <span className="read-only"><LockKeyhole size={13} aria-hidden="true" /> Read-only</span>
    </header>
    <div className="grid-tools">
      <button aria-expanded={open === 'columns'} onClick={() => toggle('columns')}><Columns3 size={15} /> Columns <span className="count">{columns.length}</span></button>
      <button aria-expanded={open === 'filters'} disabled={!filterable.length} onClick={() => toggle('filters')}><FilterIcon size={15} /> Filters <span className="count">{input.filters.length}</span></button>
      <button aria-expanded={open === 'dictionary'} onClick={() => toggle('dictionary')}><FileText size={15} /> Dictionary</button>
      {view.data && !forbidden && <span className="view-id">AnalysisView <code>{view.data.viewId}</code></span>}
    </div>
    {open === 'columns' && <fieldset className="control-panel"><legend>Visible columns</legend>
      <div className="column-options">
      {fields.map(field => <label className="check" key={field.fieldId}><input type="checkbox" checked={input.selectedColumns.includes(field.fieldId)}
        onChange={event => update({ ...input, selectedColumns: event.target.checked
          ? fields.filter(item => item.fieldId === field.fieldId || input.selectedColumns.includes(item.fieldId)).map(item => item.fieldId)
          : input.selectedColumns.filter(id => id !== field.fieldId) })} />{field.label}</label>)}
      </div>
    </fieldset>}
    {open === 'dictionary' && <Dictionary fields={fields} />}
    {open === 'filters' && chosen && <form className="filter-form" onSubmit={addFilter} noValidate>
      <label>Filter column<select value={chosen.fieldId} onChange={event => { setFilterField(event.target.value); setMin(''); setMax(''); setValue(''); setValidation('') }}>
        {filterable.map(field => <option key={field.fieldId} value={field.fieldId}>{field.label}</option>)}
      </select></label>
      {['category', 'boolean'].includes(chosen.dataType) ? <label>Filter value
        {chosen.allowedValues?.length || chosen.dataType === 'boolean'
          ? <select value={value} onChange={event => setValue(event.target.value)}><option value="">Choose a value</option>
            {(chosen.allowedValues?.length ? chosen.allowedValues : ['true', 'false']).map(option => <option key={option}>{option}</option>)}</select>
          : <input value={value} onChange={event => setValue(event.target.value)} />}
      </label> : <>
        <label>Minimum<input type={chosen.dataType === 'date' ? 'date' : 'number'} step="any" value={min} onChange={event => setMin(event.target.value)} /></label>
        <label>Maximum<input type={chosen.dataType === 'date' ? 'date' : 'number'} step="any" value={max} onChange={event => setMax(event.target.value)} /></label>
      </>}
      <button className="primary">Apply filter</button>
    </form>}
    {validation && <p className="field-error control-error" role="alert">{validation}</p>}
    {!!input.filters.length && <div className="filter-strip" aria-label={filtersLabel}>
      <strong>{filtersLabel}</strong>
      {input.filters.map(filter => {
        const label = fields.find(field => field.fieldId === filter.fieldId)?.label
        const display = filter.value ?? [filter.min == null ? '' : '≥ ' + filter.min, filter.max == null ? '' : '≤ ' + filter.max].filter(Boolean).join(' and ')
        return <button key={filter.fieldId} className="filter-chip" aria-label={'Remove ' + label + ' filter'}
          onClick={() => update({ ...input, filters: input.filters.filter(item => item.fieldId !== filter.fieldId) })}>{label} {display} <span aria-hidden="true">×</span></button>
      })}
      <button onClick={clear}>Clear filters</button>
    </div>}
    <SessionError error={failed} report={onError} />
    {failed || view.pending || rows.pending || !rows.data
      ? <State loading={!failed && (view.pending || rows.pending || !rows.data)} error={failed} retry={view.error ? view.retry : chartFailure ? () => {
        setScopeFailure(undefined)
        view.retry()
      } : rows.retry} />
      : rows.data.suppressed ? <State variant="privacy">The analysis service withheld this cohort under its minimum-size policy.</State>
        : rows.data.total === 0 ? <div data-screen="S-10e"><State>No rows match the current filters. {!!input.filters.length && <button onClick={clear}>Clear filters</button>}</State></div>
          : <DataGrid fields={columns.filter(field => view.data?.selectedColumns.includes(field.fieldId))} rows={rows.data} axes={charts ? axes : undefined} />}
    {rows.data && !failed && <div className="grid-footer">
      <label className="inline-label">Rows per page<select value={size} onChange={event => { setPage(1); setSize(Number(event.target.value)) }}><option>10</option><option>25</option><option>50</option></select></label>
      <Pager total={rows.data.total} page={page} pageSize={size} onPage={setPage} />
    </div>}
  </section>

  if (!charts) return browse
  return <><div className="split-toolbar"><label className="split-control">Table width<input type="range" min="36" max="66"
    value={split} onChange={event => setSplit(Number(event.target.value))} /></label></div>
    <div className="split" style={{ gridTemplateColumns: split + '% minmax(0, 1fr)' }}>
    {browse}
    <div className="chart-side">
      {!forbidden && !rows.data?.suppressed && <ChartWorkspace view={view.data} fields={columns} onChartFields={setAxes}
        onScopeFailure={onScopeFailure} />}
    </div>
  </div></>
}

function displayCell(value: Cell | undefined, type: Field['dataType']) {
  if (type === 'number') {
    const number = typeof value === 'string' && value.trim() ? Number(value) : value
    return typeof number === 'number' && Number.isFinite(number) ? String(number) : '—'
  }
  if (type === 'boolean') {
    if (value === true || (typeof value === 'string' && /^(true|yes|1)$/i.test(value))) return 'Yes'
    if (value === false || (typeof value === 'string' && /^(false|no|0)$/i.test(value))) return 'No'
    return '—'
  }
  return typeof value === 'string' && value.trim() ? value : '—'
}

function DataGrid({ fields, rows, axes }: { fields: Field[]; rows: Page<Row>; axes?: { xField: string; yField?: string; groupField?: string } }) {
  function fieldRole(id: string) {
    return id === axes?.xField ? 'X-axis' : id === axes?.yField ? 'Y-axis' : id === axes?.groupField ? 'Group' : undefined
  }
  return <div className="data-scroll" tabIndex={0} role="region" aria-label="Scrollable analysis data">
    <table className="data-grid" aria-label="Analysis results">
      <thead><tr><th scope="col" className="record">Row</th>{fields.map(field => <th scope="col" key={field.fieldId} data-chart-field={fieldRole(field.fieldId)}>
        <span>{field.label}</span>{fieldRole(field.fieldId) && <small>{' '}{fieldRole(field.fieldId)}</small>}
      </th>)}</tr></thead>
      <tbody>{rows.items.map((row, index) => {
        const number = (rows.page - 1) * rows.pageSize + index + 1
        return <tr key={number}><th scope="row" className="record">{number}</th>
          {fields.map(field => <td key={field.fieldId} data-chart-field={fieldRole(field.fieldId)} className={field.dataType === 'number' ? 'numeric' : undefined}>
            {displayCell(row[field.fieldId], field.dataType)}
          </td>)}
        </tr>
      })}</tbody>
    </table>
  </div>
}
