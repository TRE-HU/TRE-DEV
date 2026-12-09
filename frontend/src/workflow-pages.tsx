import { useCallback, useEffect, useRef, useState, type FormEvent } from 'react'
import { ClipboardCheck, Database, Upload } from 'lucide-react'
import { Link, useLocation, useNavigate, useParams } from 'react-router-dom'
import { useTre } from './app'
import type { FieldChange, Intake, StructuralReport, UploadInput } from './api/workflows'
import { ApiError, type Field } from './api/types'
import { Dictionary } from './catalogue'
import { ActivityTable, AuditReference, DatasetAuditTabs, ProvenanceDetails } from './activity'
import { PageTitle, Pager, State, Status, errorMessage, useResource } from './ui'
import { findAnswers, languages, parseDefinitions } from './api/answers'
import { AnswerTranslations, QuestionPrompt, openQuestions, type Question } from './questions'

const intakeUrl = (id: string, step: string) => '/coordinator/datasets/' + encodeURIComponent(id) + '/' + step
const reviewUrl = (id: string) => '/custodian/requests/' + encodeURIComponent(id)

export function UploadDataset() {
  const { api, onError } = useTre()
  const [file, setFile] = useState<File>()
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [institution, setInstitution] = useState('')
  const [schema, setSchema] = useState<UploadInput['schema']>('generic')
  const [synthetic, setSynthetic] = useState(false)
  const [report, setReport] = useState<StructuralReport>()
  const [error, setError] = useState('')
  const [conflict, setConflict] = useState(false)
  const [busy, setBusy] = useState<'checking' | 'uploading'>()
  // Option A: translate yes/no answers. Option B: optional local definitions file.
  const [translate, setTranslate] = useState(true)
  const [language, setLanguage] = useState('auto')
  const [terms, setTerms] = useState<{ file: File; count: number }>()
  const [termsError, setTermsError] = useState('')
  const termsInput = useRef<HTMLInputElement>(null)
  const fileInput = useRef<HTMLInputElement>(null)
  const uploadRequest = useRef<AbortController | undefined>(undefined)
  const navigate = useNavigate()
  useEffect(() => () => uploadRequest.current?.abort(), [])

  function choose(next?: File) {
    setReport(undefined); setConflict(false); setError('')
    if (next && !/\.csv$/i.test(next.name)) {
      setFile(undefined)
      setError('Choose a CSV file.')
      return
    }
    setFile(next)
  }
  function currentInput(): UploadInput | undefined {
    if (!file) { setError('Select a CSV file to continue.'); return }
    if ((import.meta.env.DEV && api.demo) && !synthetic) { setError('Confirm that this file contains synthetic data only.'); return }
    return { file, title: title.trim() || file.name, description: description.trim(), sourceInstitution: institution.trim(), schema, synthetic }
  }
  async function preliminary() {
    const input = currentInput()
    if (!input || !api.workflows.preliminaryCheck) return
    setError(''); setBusy('checking')
    try { setReport(await api.workflows.preliminaryCheck(input)) }
    catch (error) { setError(errorMessage(error)); onError(error) }
    finally { setBusy(undefined) }
  }
  async function submit(event: FormEvent) {
    event.preventDefault()
    if (uploadRequest.current) return
    const input = currentInput()
    if (!input) return
    setError(''); setConflict(false); setBusy('uploading')
    const controller = new AbortController()
    uploadRequest.current = controller
    try {
      const result = await api.workflows.upload(input, controller.signal)
      if (controller.signal.aborted) return
      const notes = result.status === 'Checked' ? await applyUploadOptions(result.datasetId, input.file, result.fields ?? []) : []
      if (controller.signal.aborted) return
      navigate(intakeUrl(result.datasetId, 'check'), { state: { uploaded: {
        datasetId: result.datasetId, provenance: result.provenance, objectId: result.objectId,
      }, askQuestions: result.status === 'Checked', notes } })
    }
    catch (error) {
      if (controller.signal.aborted) return
      const isConflict = error instanceof ApiError && error.status === 409 && error.code === 'ORIGINAL_OBJECT_EXISTS'
      setConflict(isConflict)
      setError(isConflict
        ? 'The service rejected an overwrite of the original object. Follow the new-upload or versioning policy before retrying.'
        : errorMessage(error))
      onError(error)
    }
    finally {
      uploadRequest.current = undefined
      if (!controller.signal.aborted) setBusy(undefined)
    }
  }
  // After a successful upload: import the definitions file (B) and record answers that need translating (A).
  // A failure here never undoes the upload; it is reported on the check screen instead.
  async function applyUploadOptions(datasetId: string, upload: File, fields: Intake['fields'] & object) {
    const notes: string[] = []
    if (terms && api.workflows.importTerms) {
      try { await api.workflows.importTerms(datasetId, terms.file) }
      catch (error) { notes.push('The definitions file was not imported: ' + errorMessage(error)) }
    }
    if (translate && api.workflows.saveAnswers) {
      const found = findAnswers(await upload.text(), fields.filter(field => field.dataType === 'boolean').map(field => field.fieldId),
        fields.filter(field => field.isIdentifier).map(field => field.fieldId), language)
      if (found.length) {
        try { await api.workflows.saveAnswers(datasetId, found) }
        catch (error) { notes.push('Answers to translate were not saved: ' + errorMessage(error)) }
      }
    }
    return notes
  }
  async function chooseTerms(next?: File) {
    setTermsError(''); setTerms(undefined)
    if (!next) return
    const parsed = parseDefinitions(await next.text())
    if ('error' in parsed) { setTermsError(parsed.error + ' Download the template to see the layout.'); return }
    setTerms({ file: next, count: parsed.terms.length })
  }
  function downloadTemplate() {
    const csv = 'term,definition\nLDL,"Lower than detectable limit: the lab found no virus. Not a missing value."\nCCC,Comprehensive Care Centre (the HIV clinic)\n'
    const link = document.createElement('a')
    link.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv' }))
    link.download = 'local_definitions_template.csv'
    link.click()
    URL.revokeObjectURL(link.href)
  }
  const options = !!api.workflows.saveAnswers || !!api.workflows.importTerms

  return <section className="workspace operations-workspace operations-upload" data-screen="S-03">
    <PageTitle title="Upload dataset" icon={<Upload size={20} />}><Link className="button" to="/coordinator/datasets">My datasets</Link></PageTitle>
    <form className="panel workflow-form" onSubmit={submit}><h2>Study dataset</h2><div className="panel-body">
      <div className="upload-setup">
      <div className="file-drop" onDragOver={event => event.preventDefault()} onDrop={event => {
        event.preventDefault()
        if (busy) return
        if (event.dataTransfer.files.length !== 1) { setError('Drop one CSV file at a time.'); return }
        if (fileInput.current) fileInput.current.value = ''
        choose(event.dataTransfer.files[0])
      }}>
        <label htmlFor="dataset-file">Dataset file</label>
        <p id="dataset-format">Drag one CSV here or choose a file.{(import.meta.env.DEV && api.demo) && ' Demo limit is 5 MB.'}</p>
        <input ref={fileInput} id="dataset-file" className="dataset-file" type="file" accept=".csv,text/csv"
          aria-describedby="dataset-format" disabled={!!busy} onChange={event => {
            const next = event.currentTarget.files?.[0]
            if (next) choose(next)
            event.currentTarget.value = ''
          }} />
        <button type="button" disabled={!!busy} onClick={() => fileInput.current?.click()}>{file ? 'Replace file' : 'Browse files'}</button>
        {file && <div className="actions selected-file" aria-live="polite"><strong>{file.name}</strong><span>{file.size.toLocaleString()} bytes</span>
          <button type="button" disabled={!!busy} onClick={() => choose()}>Remove file</button></div>}
      </div>
      <fieldset className="upload-metadata" disabled={!!busy}><legend>Dataset metadata</legend>
        <label>Dataset title<input value={title} onChange={event => setTitle(event.target.value)} placeholder={file?.name} /></label>
        <label>Source institution<input value={institution} onChange={event => setInstitution(event.target.value)} /></label>
        <label>Description<textarea value={description} onChange={event => setDescription(event.target.value)} /></label>
        {import.meta.env.DEV && api.demo && <><label>Schema profile<select value={schema} onChange={event => {
          setSchema(event.target.value === 'kisumu' ? 'kisumu' : 'generic'); setReport(undefined)
        }}><option value="generic">General CSV</option><option value="kisumu">Kisumu baseline example</option></select></label>
          <label className="synthetic-confirm"><input type="checkbox" checked={synthetic} onChange={event => {
            setSynthetic(event.target.checked); setReport(undefined)
          }} /> This file contains synthetic data only</label>
          <p>Demo files are inspected locally. Use fictional data only. No file is transferred.</p></>}
      </fieldset>
      </div>
      {options && <fieldset className="upload-options" disabled={!!busy}><legend>Upload options</legend>
        {api.workflows.saveAnswers && <div className="upload-option">
          <h3>Option A · Translate answers to English</h3>
          <p>Finds yes/no answers written in another language (for example Ndiyo, हाँ or nahi) and asks you to confirm each one in English.</p>
          <label className="check"><input type="checkbox" checked={translate} onChange={event => setTranslate(event.target.checked)} /> Look for answers to translate</label>
          <label>Language of the answers<select value={language} disabled={!translate} onChange={event => setLanguage(event.target.value)}>
            <option value="auto">Work it out from the answers</option>{languages.map(([code, name]) => <option key={code} value={code}>{name}</option>)}
          </select></label>
          <p className="hint">Known words are suggested from a built-in dictionary.{api.workflows.translateAnswer && ' For other words you can ask an online translator, one word at a time. Only that word is sent.'} You confirm every answer.</p>
        </div>}
        {api.workflows.importTerms && <div className="upload-option">
          <h3>Option B · Local definitions (optional)</h3>
          <p>Upload your site's abbreviations and their meanings, so you are not asked about each one.</p>
          <label htmlFor="definitions-file">Local terms file</label>
          <p id="definitions-format" className="hint">A CSV with two columns named term and definition.</p>
          <input ref={termsInput} id="definitions-file" type="file" accept=".csv,text/csv" aria-describedby="definitions-format" onChange={event => void chooseTerms(event.currentTarget.files?.[0])} />
          {terms && <p className="actions" aria-live="polite"><strong>{terms.file.name}</strong><span>{terms.count} definition(s)</span>
            <button type="button" onClick={() => { void chooseTerms(); if (termsInput.current) termsInput.current.value = '' }}>Remove definitions file</button></p>}
          {termsError && <p className="field-error" role="alert" data-screen="S-03e">{termsError}</p>}
          <div className="actions"><button type="button" onClick={downloadTemplate}>Download a blank template</button></div>
        </div>}
      </fieldset>}
      {report && <CheckReport report={report} title="Preliminary file checks" />}
      {error && <p role="alert" data-screen={conflict ? 'S-03e' : undefined} className="field-error">{error}</p>}
      {busy && <State loading />}
      <div className="actions upload-actions">
        {import.meta.env.DEV && api.demo && <button type="button" disabled={!!busy || !file} onClick={() => void preliminary()}>Check selected file</button>}
        <button className="primary" disabled={!!busy}>{busy === 'uploading' ? 'Uploading…' : 'Upload dataset'}</button>
      </div>
    </div></form>
  </section>
}

export function CoordinatorDatasets() {
  const { api, onError } = useTre()
  const load = useCallback((signal: AbortSignal) => api.workflows.datasets(signal), [api])
  const resource = useResource(load, 'coordinator-datasets')
  const [search, setSearch] = useState('')
  const [status, setStatus] = useState('')
  const [sort, setSort] = useState('newest')
  const [page, setPage] = useState(1)
  useEffect(() => { if (resource.error) onError(resource.error) }, [resource.error, onError])
  const items = resource.data ?? []
  const matching = items.filter(item => (!status || item.status === status)
    && [item.title, item.filename, item.sourceInstitution].join(' ').toLowerCase().includes(search.trim().toLowerCase()))
    .sort((a, b) => sort === 'title' ? (a.title ?? a.filename).localeCompare(b.title ?? b.filename)
      : (b.provenance?.uploadedAt ?? '').localeCompare(a.provenance?.uploadedAt ?? ''))
  const activePage = Math.min(page, Math.max(1, Math.ceil(matching.length / 10)))
  return <section className="workspace operations-workspace operations-datasets">
    <PageTitle title="My datasets" icon={<Database size={20} />}><Link className="button primary" to="/coordinator/uploads/new">Upload dataset</Link></PageTitle>
    <section className="panel"><h2>Contributed datasets{resource.data && ' · ' + items.length}</h2>
      <div className="table-tools discovery-tools">
        <label>Search datasets<input type="search" value={search} onChange={event => { setSearch(event.target.value); setPage(1) }} /></label>
        <label>Dataset status<select value={status} onChange={event => { setStatus(event.target.value); setPage(1) }}>
          <option value="">All statuses</option>{[...new Set(items.map(item => item.status))].sort().map(value => <option key={value} value={value}>{value}</option>)}
        </select></label>
        <label>Sort by<select value={sort} onChange={event => { setSort(event.target.value); setPage(1) }}>
          <option value="newest">Newest first</option><option value="title">Title</option>
        </select></label>
        <button onClick={() => { setSearch(''); setStatus(''); setPage(1) }}>Clear search</button>
      </div>
      {resource.pending || resource.error ? <State loading={resource.pending} error={resource.error} retry={resource.retry} /> :
        matching.length ? <><div className="table-scroll operations-table" tabIndex={0} role="region" aria-label="Scrollable contributed datasets"><table className="list-table"><thead><tr><th>Dataset</th><th>Filename</th><th>Institution</th>
          <th>Status</th><th>Uploaded</th><th>Actions</th></tr></thead><tbody>{matching.slice((activePage - 1) * 10, activePage * 10).map(item => <tr key={item.datasetId}>
            <td><Link className="item-link" to={intakeUrl(item.datasetId, 'check')}>{item.title ?? item.filename}</Link></td><td>{item.filename}</td>
            <td>{item.sourceInstitution ?? '—'}</td><td><Status value={item.status} /></td><td>{item.provenance?.uploadedAt ?? '—'}</td>
            <td><div className="actions"><Link to={intakeUrl(item.datasetId, 'prepare')}>Preparation</Link><Link to={intakeUrl(item.datasetId, 'activity')}>Activity</Link></div></td>
          </tr>)}</tbody></table></div><Pager total={matching.length} page={activePage} pageSize={10} onPage={setPage} /></>
          : <State>{items.length ? 'No datasets match your search.' : <>No contributed datasets. <Link to="/coordinator/uploads/new">Upload a CSV to get started.</Link></>}</State>}
    </section>
  </section>
}

function CheckReport({ report, title }: { report: StructuralReport; title: string }) {
  return <section className="panel check-report"><h2>{title}</h2><div className="panel-body">
    <p className="operations-verdict" data-blocked={report.errors.length > 0} role="status">
      {report.errors.length ? 'Blocking issues found' : 'Structural checks passed'}
    </p>
    {report.errors.length > 0 && <section className="operations-findings">
      <h3>Blocking errors</h3><ul>{report.errors.map(issue => <li key={issue}>{issue}</li>)}</ul>
      <p>Correct the CSV and submit it as a new upload. The previous original stays associated with its existing dataset record.</p>
    </section>}
    {report.warnings.length > 0 && <section className="operations-findings operations-warnings">
      <h3>Warnings</h3><ul>{report.warnings.map(warning => <li key={warning}>{warning}</li>)}</ul>
    </section>}
    <dl className="account-summary">
      <div><dt>Detected shape</dt><dd>{report.rowCount} rows × {report.columnCount} columns</dd></div>
      {report.malformedCount !== undefined && <div><dt>Malformed rows</dt><dd>{report.malformedCount}</dd></div>}
      {report.required.length > 0 && <div><dt>Expected fields</dt><dd>{report.required.join(', ')}</dd></div>}
      <div><dt>Detected headers</dt><dd>{report.headers.join(', ') || 'No headers detected'}</dd></div>
    </dl>
  </div></section>
}

const intakeScreens = { check: 'S-04', terms: 'S-05', prepare: 'S-06' } as const
export function IntakePage({ step }: { step: keyof typeof intakeScreens }) {
  const { api, onError } = useTre()
  const { datasetId = '' } = useParams()
  const heading = useRef<HTMLDivElement>(null)
  const location = useLocation()
  const uploaded = location.state?.uploaded as Pick<Intake, 'datasetId' | 'provenance' | 'objectId'> | undefined
  const askQuestions = step === 'check' && uploaded?.datasetId === datasetId && location.state?.askQuestions === true
  const notes = (uploaded?.datasetId === datasetId ? location.state?.notes : undefined) as string[] | undefined
  const load = useCallback((signal: AbortSignal) => api.workflows.intake(datasetId, signal), [api, datasetId])
  const resource = useResource(load, datasetId + ':' + step)
  useEffect(() => { if (resource.error) onError(resource.error) }, [resource.error, onError])
  const title = { check: 'Check report', terms: 'Document local terms', prepare: 'Process and prepare dataset' }[step]
  return <section className="workspace operations-workspace operations-intake" data-screen={intakeScreens[step]}>
    <div ref={heading} tabIndex={-1} role="group" aria-label={title}>
      <PageTitle title={title} icon={<Database size={20} />}><Link className="button" to="/coordinator/datasets">My datasets</Link></PageTitle>
    </div>
    {resource.data && <DatasetAuditTabs id={datasetId} />}
    {!resource.data ? <State loading={resource.pending} error={resource.error} retry={resource.retry} /> :
      <>{uploaded?.datasetId === datasetId && <p className="scope-note" role="status">{(import.meta.env.DEV && api.demo) ? 'Simulated upload completed.' : 'Upload accepted by the server.'}</p>}
        {notes?.map(note => <p key={note} className="field-error">{note}</p>)}
        <IntakeDetails key={datasetId + ':' + step} item={{ ...resource.data,
          objectId: resource.data.objectId ?? (uploaded?.datasetId === datasetId ? uploaded.objectId : undefined), provenance: {
          ...(uploaded?.datasetId === datasetId ? uploaded.provenance : undefined), ...resource.data.provenance,
        } }} step={step} reload={resource.retry} askQuestions={askQuestions} onQuestionsClosed={() => heading.current?.focus()} /></>}
  </section>
}

function IntakeDetails({ item, step, reload, askQuestions, onQuestionsClosed }: {
  item: Intake; step: keyof typeof intakeScreens; reload: () => void; askQuestions?: boolean; onQuestionsClosed: () => void
}) {
  const { api, onError } = useTre()
  const [term, setTerm] = useState(item.localTerms[0]?.term ?? '')
  const [definition, setDefinition] = useState(item.localTerms[0]?.definition ?? '')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  // Open questions (answers to translate, terms to define) are asked one at a time in a pop-up.
  const [questions, setQuestions] = useState<Question[]>()
  const asked = useRef(false)
  const waiting = item.status === 'Checked' ? openQuestions(item).length : 0
  const location = useLocation()
  const navigate = useNavigate()
  useEffect(() => {
    if (askQuestions && !asked.current && item.status === 'Checked') {
      asked.current = true
      const open = openQuestions(item)
      if (open.length) setQuestions(open)
      // Ask only once after upload, even when the page reloads the dataset.
      navigate(location.pathname, { replace: true, state: { ...location.state, askQuestions: false } })
    }
  }, [askQuestions, item, navigate, location.pathname, location.state])
  const closeQuestions = () => {
    setQuestions(undefined)
    reload()
    // The reload replaces the dialog opener. Return focus to the persistent page heading.
    requestAnimationFrame(onQuestionsClosed)
  }
  const ask = (list = openQuestions(item)) => { if (list.length) setQuestions(list) }
  async function importTerms(file?: File) {
    if (!file || !api.workflows.importTerms) return
    const parsed = parseDefinitions(await file.text())
    if ('error' in parsed) { setError(parsed.error); return }
    setBusy(true); setError('')
    try { await api.workflows.importTerms(item.datasetId, file); reload() }
    catch (error) { setError(errorMessage(error)); onError(error) }
    finally { setBusy(false) }
  }
  const checked = item.status === 'Checked'
  const readyToPrepare = checked && item.localTerms.every(row => row.definition.trim()) && !(item.fields ?? []).some(needsEnglishLabel)

  async function submit(event: FormEvent) {
    event.preventDefault()
    if (step === 'terms' && (!term.trim() || !definition.trim())) { setError('Enter a local term and definition.'); return }
    setBusy(true); setError('')
    try {
      if (step === 'terms') {
        await api.workflows.saveTerm(item.datasetId, term.trim(), definition.trim())
        navigate(intakeUrl(item.datasetId, 'prepare'))
      } else {
        if (item.prepared && api.workflows.process) await api.workflows.process(item.datasetId)
        else await api.workflows.prepare(item.datasetId)
        reload()
      }
    } catch (error) { setError(errorMessage(error)); onError(error) }
    finally { setBusy(false) }
  }

  return <section className="panel workflow-form intake-details">
    <header className="operations-dataset-heading"><h2>{item.title ?? item.filename}</h2><Status value={item.status} /></header>
    <div className="panel-body operations-intake-layout">
    <div className="operations-intake-flow">
    {(import.meta.env.DEV && api.demo) && <p>The demo checks the selected CSV in memory and simulates preparation. Analysis values come from the synthetic source or its row-completeness summary.</p>}
    {step === 'check' && item.checkReport && <div data-screen={item.status === 'CheckFailed' ? 'S-04e' : undefined}>
      <CheckReport report={item.checkReport} title={(import.meta.env.DEV && api.demo) ? 'Simulated structural check report' : 'Server structural check report'} /></div>}
    {item.issues.length > 0 && (!item.checkReport || step !== 'check') && <section className="operations-findings" data-screen={item.status === 'CheckFailed' ? 'S-04e' : undefined}>
      <h3>Dataset issues</h3><ul>{item.issues.map(issue => <li key={issue}>{issue}</li>)}</ul>
    </section>}
    {questions && <QuestionPrompt item={item} questions={questions} onClose={closeQuestions} />}
    {waiting > 0 && <p className="scope-note attention" role="status">{waiting} question(s) about this dataset still need an answer.{' '}
      <button onClick={() => ask()}>Answer {waiting} open question(s)</button></p>}
    {step !== 'prepare' && item.answerTranslations && <AnswerTranslations item={item}
      onReview={() => ask(openQuestions(item, { allAnswers: !openQuestions(item, { terms: false }).length, terms: false }))} />}
    {step === 'check' && <div className="actions">
      {checked && <Link className="button primary" to={intakeUrl(item.datasetId, 'local-terms')}>Document local terms</Link>}
      {checked && <Link className="button" to={intakeUrl(item.datasetId, 'prepare')}>Preparation</Link>}
      <button onClick={reload}>Refresh check report</button><Link className="button" to="/coordinator/uploads/new">Upload another dataset</Link>
    </div>}
    {step === 'terms' && checked && <form className="account-form" onSubmit={submit} noValidate>
      <h3>Local terms</h3>
      {item.localTerms.length > 0 && <ul className="operations-terms">{item.localTerms.map(row => <li key={row.term}>
        <button type="button" onClick={() => { setTerm(row.term); setDefinition(row.definition) }}>{row.term}</button>
        {' '}{row.definition || 'Definition required'}{row.acceptedTranslation && ' · ' + row.acceptedTranslation}
        {row.translationStatus && ' · ' + row.translationStatus}</li>)}</ul>}
      {api.workflows.importTerms && <><label>Import local terms file
        <input type="file" accept=".csv,text/csv" aria-describedby="terms-file-format" disabled={busy} onChange={event => { void importTerms(event.currentTarget.files?.[0]); event.currentTarget.value = '' }} /></label>
        <p id="terms-file-format" className="hint">A CSV with two columns named term and definition. Terms you have already defined are kept.</p></>}
      <label>Local term<input value={term} onChange={event => setTerm(event.target.value)} required /></label>
      <label>Definition<textarea value={definition} onChange={event => setDefinition(event.target.value)} required /></label>
      {error && <p className="field-error" role="alert" data-screen="S-05e">{error}</p>}
      <div className="actions"><button className="primary" disabled={busy}>Save term and continue</button></div>
    </form>}
    {step === 'prepare' && <section className="operations-preparation" aria-labelledby="preparation-step-heading">
      <h3 id="preparation-step-heading">Preparation and processing</h3>
      {item.localTerms.length > 0 && <ul className="operations-terms">{item.localTerms.map(row => <li key={row.term}>{row.term} · {row.definition || 'Definition required'}</li>)}</ul>}
      {api.workflows.updateField && !!item.fields?.length && <FieldReview item={item} reload={reload} />}
      {item.prepared && api.workflows.process && checked && <p>The dictionary is prepared. Submit the dataset for server processing before analysis.</p>}
      <div className="actions"><form onSubmit={submit}><button className="primary" disabled={busy || !readyToPrepare}>
        {busy ? 'Submitting…' : api.workflows.process ? item.prepared ? 'Process analysis dataset' : 'Prepare dictionary' : 'Prepare analysis dataset'}</button></form>
        {checked && <Link className="button" to={intakeUrl(item.datasetId, 'local-terms')}>Edit local terms</Link>}
        {[ 'Uploaded', 'Processing' ].includes(item.status) && <button onClick={reload}>Refresh processing status</button>}</div>
      {error && <p className="field-error" role="alert">{error}</p>}
    </section>}
    {!!item.fields?.length && <section className="panel metadata-dictionary"><h2>{item.status === 'AnalysisReady' ? 'Prepared data dictionary' : 'Data dictionary'}</h2>
      <Dictionary fields={item.fields} showClassification /></section>}
    </div>
    <aside className="operations-dataset-details" aria-labelledby="dataset-details-heading">
      <h3 id="dataset-details-heading">Dataset details</h3>
      <dl className="account-summary">
        <div><dt>Dataset ID</dt><dd><code>{item.datasetId}</code></dd></div>
        <div><dt>Filename</dt><dd>{item.filename}</dd></div>
        {item.objectId && <div><dt>Original object ID</dt><dd><code>{item.objectId}</code></dd></div>}
        {item.analysisObjectId && <div><dt>Analysis object ID</dt><dd><code>{item.analysisObjectId}</code></dd></div>}
        {item.sourceInstitution && <div><dt>Source institution</dt><dd>{item.sourceInstitution}</dd></div>}
        {item.description && <div><dt>Description</dt><dd>{item.description}</dd></div>}
      </dl>
      {item.provenance && Object.keys(item.provenance).length > 0 && <ProvenanceDetails value={item.provenance} />}
    </aside>
  </div></section>
}

export function ReviewQueue() {
  const { api, onError } = useTre()
  const load = useCallback((signal: AbortSignal) => api.workflows.reviewQueue(signal), [api])
  const resource = useResource(load, 'queue')
  const [search, setSearch] = useState('')
  const [status, setStatus] = useState('pending')
  const [page, setPage] = useState(1)
  const showRequested = (resource.data ?? []).some(item => item.downloadRequested !== undefined)
  const matching = (resource.data ?? []).filter(item =>
    (status === 'all' || (status === 'pending' ? ['Submitted', 'InReview'].includes(item.status) : status === item.status))
    && [item.datasetTitle, item.projectTitle, item.requesterName].join(' ').toLowerCase().includes(search.trim().toLowerCase()))
  const activePage = Math.min(page, Math.max(1, Math.ceil(matching.length / 10)))
  useEffect(() => { if (resource.error) onError(resource.error) }, [resource.error, onError])
  return <section className="workspace operations-workspace operations-queue" data-screen="S-09"><PageTitle title="Review queue" icon={<ClipboardCheck size={20} />} />
    <section className="panel"><div className="table-tools">
      <label>Request status<select value={status} onChange={event => { setStatus(event.target.value); setPage(1) }}>
        <option value="pending">Pending review</option><option value="Approved">Approved</option><option value="Denied">Denied</option><option value="all">All requests</option>
      </select></label><label>Search requests<input type="search" value={search} onChange={event => { setSearch(event.target.value); setPage(1) }} /></label>
    </div>{resource.pending || resource.error ? <State loading={resource.pending} error={resource.error} retry={resource.retry} /> :
      matching.length ? <><div className="table-scroll operations-table" tabIndex={0} role="region" aria-label="Scrollable access requests"><table className="list-table"><thead><tr><th>Dataset</th><th>Project</th><th>Requester</th>{showRequested && <th>Download requested</th>}<th>Status</th></tr></thead><tbody>
        {matching.slice((activePage - 1) * 10, activePage * 10).map(item => <tr key={item.requestId}><td><Link to={reviewUrl(item.requestId)}>{item.datasetTitle}</Link></td>
          <td>{item.projectTitle}</td><td>{item.requesterName}</td>{showRequested && <td>{item.downloadRequested ? 'Yes' : 'No'}</td>}<td><Status value={item.status} />{item.approvedUntil && <> until {item.approvedUntil}</>}{item.accessExpired && <> <span className="badge expired">Expired</span></>}</td></tr>)}
      </tbody></table></div><Pager total={matching.length} page={activePage} pageSize={10} onPage={setPage} /></> : <State>No matching access requests.</State>}</section>
  </section>
}

export function ReviewRequest() {
  const { api, onError } = useTre()
  const { requestId = '' } = useParams()
  const load = useCallback((signal: AbortSignal) => api.workflows.review(requestId, signal), [api, requestId])
  const resource = useResource(load, requestId)
  const [decision, setDecision] = useState<'Approved' | 'Denied'>('Approved')
  const [reason, setReason] = useState('')
  const [allowDownload, setAllowDownload] = useState(false)
  const [missingReason, setMissingReason] = useState(false)
  const [approvedUntil, setApprovedUntil] = useState('')
  const [showHistory, setShowHistory] = useState(false)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  useEffect(() => { if (resource.error) onError(resource.error) }, [resource.error, onError])
  async function submit(event: FormEvent) {
    event.preventDefault()
    const missing = decision === 'Denied' && !reason.trim()
    setMissingReason(missing)
    if (missing) return
    setError(''); setBusy(true)
    try { await api.workflows.decide(requestId, decision, decision === 'Denied' ? reason.trim() : undefined, allowDownload, approvedUntil || undefined); resource.retry() }
    catch (error) { setError(errorMessage(error)); onError(error) }
    finally { setBusy(false) }
  }
  const item = resource.data
  const pending = item && ['Submitted', 'InReview'].includes(item.status)
  const downloadGrant = item?.status === 'Approved' ? item.downloadAllowed : undefined
  return <section className="workspace operations-workspace operations-review" data-screen="S-09b"><PageTitle title="Review request" icon={<ClipboardCheck size={20} />}>
    <Link className="button" to="/custodian/requests">Back to review queue</Link>
  </PageTitle>{!item ? <State loading={resource.pending} error={resource.error} retry={resource.retry} /> :
    <div className="operations-review-layout">
      <section className="panel operations-request-evidence"><h2>{item.datasetTitle}</h2><div className="panel-body">
        <dl className="account-summary"><div><dt>Project</dt><dd>{item.projectTitle}</dd></div><div><dt>Requester</dt><dd>{item.requesterName}</dd></div>
          {item.requesterInstitution && <div><dt>Affiliation</dt><dd>{item.requesterInstitution}</dd></div>}
          {item.requesterVerification && <div><dt>Institutional verification</dt><dd>{item.requesterVerification}</dd></div>}
          <div><dt>Project access</dt><dd><Status value={item.status} /></dd></div>
          {item.submittedAt && <div><dt>Submitted at</dt><dd>{item.submittedAt}</dd></div>}
          {item.downloadRequested !== undefined && <div><dt>Researcher asked for download</dt><dd>{item.downloadRequested ? 'Yes' : 'No'}</dd></div>}
          {item.approvedUntil && <div><dt>Access until</dt><dd>{item.approvedUntil}{item.accessExpired && <> <span className="badge expired">Expired</span></>}</dd></div>}
        </dl>
        <dl className="account-summary operations-request-rationale">
          <div><dt>Research purpose</dt><dd>{item.purpose}</dd></div><div><dt>Expected benefit</dt><dd>{item.benefit}</dd></div>
        </dl>
        {(item.decidedAt || item.decidedBy || downloadGrant !== undefined || item.decisionAuditReference || item.visibleReason) && <div className="operations-recorded-decision">
          <h3>Recorded decision</h3><dl className="account-summary">
            {item.decidedAt && <div><dt>Decided at</dt><dd>{item.decidedAt}</dd></div>}
            {item.decidedBy && <div><dt>Decision actor</dt><dd>{item.decidedBy}</dd></div>}
            {downloadGrant !== undefined && <div><dt>Custodian download decision</dt><dd>{downloadGrant ? 'Approved' : 'Not granted'}</dd></div>}
            {item.decisionAuditReference && <div><dt>Decision audit reference</dt><dd><AuditReference reference={item.decisionAuditReference} /></dd></div>}
            {item.visibleReason && <div><dt>Denial reason</dt><dd>{item.visibleReason}</dd></div>}
          </dl>
        </div>}
        {(import.meta.env.DEV && api.demo) && <p>Demo decisions create simulated activity without a server audit receipt.</p>}
        <div className="actions"><button aria-expanded={showHistory} onClick={() => setShowHistory(!showHistory)}>Request history</button></div>
      </div></section>
      {pending && <section className="panel operations-decision"><h2>Access decision</h2><form className="account-form panel-body" onSubmit={submit} noValidate>
        <label>Dataset access decision<select value={decision} onChange={event => { setDecision(event.target.value as typeof decision); setMissingReason(false) }}>
          <option value="Approved">Approve access</option><option value="Denied">Deny access</option></select></label>
        {decision === 'Approved' && api.capabilities?.directDownloadGate && <label className="check">
          <input type="checkbox" checked={allowDownload} onChange={event => setAllowDownload(event.target.checked)} /> Allow governed download
        </label>}
        {decision === 'Approved' && <label>Access ends on (optional)<input type="date" value={approvedUntil} min={new Date().toLocaleDateString('en-CA')} onChange={event => setApprovedUntil(event.target.value)} /></label>}
        {decision === 'Denied' && <label>Denial reason<textarea value={reason} required aria-invalid={missingReason} aria-describedby={missingReason ? 'denial-reason-error' : undefined} onChange={event => { setReason(event.target.value); setMissingReason(false) }} /></label>}
        {missingReason && <p id="denial-reason-error" className="field-error" role="alert" data-screen="S-09e">Enter a denial reason.</p>}
        {error && <p className="field-error" role="alert">{error}</p>}
        <div className="actions"><button className={decision === 'Denied' ? 'danger' : 'primary'} disabled={busy}>Save dataset decision</button></div>
      </form></section>}
    </div>}
    {item && showHistory && <ActivityTable key={requestId + ':' + (item.decidedAt ?? '')} kind="request" id={requestId} />}
  </section>
}


// S-06: a field needs an accepted English label when its only English text would be a machine suggestion
// (mirrors needs_required_translation on the server; S2-UT-06, S2-IT-05).
function hasEnglishLabel(field: Field) {
  const label = field.label.trim()
  if (!label || label === field.fieldId) return false
  return !(field.sourceLabel && label.toLowerCase() === field.sourceLabel.trim().toLowerCase())
}
function needsEnglishLabel(field: Field) {
  return !field.isIdentifier && !!field.suggestedTranslation && !field.translationAccepted && !hasEnglishLabel(field)
}

function FieldReview({ item, reload }: { item: Intake; reload: () => void }) {
  const { api, onError } = useTre()
  const fields = item.fields ?? []
  const pending = fields.filter(needsEnglishLabel)
  const [labels, setLabels] = useState<Record<string, string>>({})
  const [reasons, setReasons] = useState<Record<string, string>>({})
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const ready = item.status === 'AnalysisReady'
  async function change(field: string, body: FieldChange, done: string) {
    if (!api.workflows.updateField) return
    setBusy(field); setError(''); setNotice('')
    try { await api.workflows.updateField(item.datasetId, field, body); setNotice(done); reload() }
    catch (error) { setError(errorMessage(error)); onError(error) }
    finally { setBusy('') }
  }
  return <section className="operations-field-review" aria-labelledby="field-review-heading">
    <h3 id="field-review-heading">Field translations and identifiers</h3>
    {pending.length > 0 ? <>
      <p className="scope-note attention" role="status">{pending.length} field(s) need an accepted English label before the dictionary can be prepared.</p>
      <ul className="operations-terms">{pending.map(field => <li key={field.fieldId}>
        <strong>{field.fieldId}</strong> · suggested translation: {field.suggestedTranslation}
        <div className="actions">
          <button type="button" disabled={!!busy} onClick={() => void change(field.fieldId, { translationAccepted: true }, 'Translation accepted for ' + field.fieldId + '.')}>Accept translation</button>
        </div>
        <label>English label for {field.fieldId}<input value={labels[field.fieldId] ?? ''} onChange={event => { const value = event.target.value; setLabels(old => ({ ...old, [field.fieldId]: value })) }} /></label>
        <div className="actions"><button type="button" disabled={!!busy || !(labels[field.fieldId] ?? '').trim()}
          onClick={() => void change(field.fieldId, { acceptedTranslation: (labels[field.fieldId] ?? '').trim() }, 'English label saved for ' + field.fieldId + '.')}>Save English label</button></div>
      </li>)}</ul></> : <p>Every field has an English label.</p>}
    {ready && <p className="scope-note" role="note">Changing an identifier mark sends this dataset back to Checked, so it must be processed again. If processing fails, the previous analysis copy is kept.</p>}
    <table className="operations-identifiers"><caption>Identifier marks</caption>
      <thead><tr><th scope="col">Field</th><th scope="col">Identifier</th><th scope="col">Change</th></tr></thead>
      <tbody>{fields.map(field => <tr key={field.fieldId}>
        <td>{field.label || field.fieldId}</td><td>{field.isIdentifier ? 'Yes (dropped before analysis)' : 'No'}</td>
        <td>{field.isIdentifier ? <>
          <label>Reason for unmarking {field.fieldId}<input value={reasons[field.fieldId] ?? ''} onChange={event => { const value = event.target.value; setReasons(old => ({ ...old, [field.fieldId]: value })) }} /></label>
          {(reasons[field.fieldId] ?? '').trim().length > 0 && (reasons[field.fieldId] ?? '').trim().length < 10 && <p className="field-error">The reason needs at least 10 characters.</p>}
          <button type="button" disabled={!!busy || (reasons[field.fieldId] ?? '').trim().length < 10}
            onClick={() => void change(field.fieldId, { isIdentifier: false, reason: (reasons[field.fieldId] ?? '').trim() }, field.fieldId + ' is no longer marked as an identifier.' + (ready ? ' Process the dataset again.' : ''))}>Unmark identifier</button></>
          : <button type="button" disabled={!!busy} onClick={() => void change(field.fieldId, { isIdentifier: true }, field.fieldId + ' is now marked as an identifier.' + (ready ? ' Process the dataset again.' : ''))}>Mark as identifier</button>}</td>
      </tr>)}</tbody></table>
    {notice && <p className="scope-note" role="status">{notice}</p>}
    {error && <p className="field-error" role="alert">{error}</p>}
  </section>
}
