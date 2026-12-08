import { useCallback, useEffect, useRef, useState, type FormEvent } from 'react'
import { CheckCircle2, FlaskConical, Mail, ShieldCheck, UserRound } from 'lucide-react'
import { Link, useLocation, useNavigate, useParams } from 'react-router-dom'
import type { AccountApi, AccountStatus, Application, ApplicationInput, ProfileChanges } from './api/accounts'
import { ApiError, type Role } from './api/types'
import { validateApplication } from './account-validation'
import { workspaces } from './roles'
import { errorMessage, PageTitle, State, useResource } from './ui'
import { useTre } from './app'

const roles = Object.keys(workspaces) as Role[]
const steps = ['Account type', 'Institutional details', 'Verification', 'Review']
const empty: ApplicationInput = {
  requestedRole: 'Researcher', fullName: '', email: '', organization: '', department: '',
  position: '', country: '', affiliation: '', interests: '', orcid: '', invitation: '', consent: false,
}

export const accountLabels: Record<AccountStatus, string> = {
  PendingEmail: 'Pending email verification',
  PendingInstitutionalReview: 'Pending institutional review',
  Approved: 'Approved',
  Rejected: 'Rejected',
  Suspended: 'Suspended',
}

export function AccountLayout({ children }: { children: React.ReactNode }) {
  return <><header className="global"><Link className="brand-link" to="/"><span className="brand"><span className="brand-mark"><FlaskConical size={17} /></span>Global Health TRE</span></Link></header>
    <main className="login-screen"><section className="panel login account-panel">{children}</section></main></>
}

export function Registration({ api, demo }: { api: AccountApi; demo: boolean }) {
  const [input, setInput] = useState(empty)
  const [step, setStep] = useState(0)
  const [errors, setErrors] = useState<ReturnType<typeof validateApplication>>({})
  const [failure, setFailure] = useState('')
  const [saving, setSaving] = useState(false)
  const heading = useRef<HTMLHeadingElement>(null)
  const navigate = useNavigate()
  useEffect(() => { if (step > 0) heading.current?.focus() }, [step])

  function edit<K extends keyof ApplicationInput>(field: K, value: ApplicationInput[K]) {
    setInput(previous => ({ ...previous, [field]: value }))
    setErrors(previous => ({ ...previous, [field]: undefined }))
  }

  async function advance(event: FormEvent) {
    event.preventDefault()
    setFailure('')
    const invalid = validateApplication(input, step)
    if (import.meta.env.DEV && demo && step === 1 && !input.email.trim().toLowerCase().endsWith('@example.test')) invalid.email = 'Use a synthetic @example.test address in demo mode.'
    setErrors(invalid)
    if (Object.keys(invalid).length) return
    setSaving(true)
    try {
      if (step === 2 && input.requestedRole !== 'Researcher' && input.invitation?.trim()) {
        const invitation = await api.resolveInvitation(input.invitation.trim())
        if (!invitation.eligible) { setErrors({ invitation: 'This invitation is invalid, expired or unavailable.' }); return }
      }
      if (step < 3) { setStep(step + 1); return }
      const cleaned = Object.fromEntries(Object.entries(input).map(([key, value]) => [key, typeof value === 'string' ? value.trim() : value])) as ApplicationInput
      if (cleaned.requestedRole !== 'Researcher') { delete cleaned.interests; delete cleaned.orcid }
      if (cleaned.requestedRole === 'Researcher') delete cleaned.invitation
      const application = await api.apply(cleaned)
      navigate('/account/applications/' + encodeURIComponent(application.applicationId), { state: { submitted: true } })
    } catch (error) { setFailure(errorMessage(error)) }
    finally { setSaving(false) }
  }

  function field(key: Exclude<keyof ApplicationInput, 'requestedRole' | 'consent'>, label: string, options: { type?: string; optional?: boolean; multiline?: boolean } = {}) {
    const id = 'application-' + key
    const props = {
      id, name: key, value: input[key] ?? '', required: !options.optional, maxLength: options.multiline ? 1000 : 200,
      'aria-invalid': !!errors[key], 'aria-describedby': errors[key] ? id + '-error' : undefined,
      onChange: (event: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => edit(key, event.target.value),
    }
    return <div className={options.multiline ? 'field full-width' : 'field'}><label htmlFor={id}>{label}{options.optional && ' (optional)'}</label>
      {options.multiline ? <textarea {...props} /> : <input {...props} type={options.type ?? 'text'} />}
      {errors[key] && <small id={id + '-error'} className="field-error">{errors[key]}</small>}
    </div>
  }

  return <AccountLayout>
    <h1>Request a TRE account</h1>
    <p>Workspace access requires institutional review and a role assigned by the TRE.</p>
    {import.meta.env.DEV && demo && <p className="login-demo">Demo application. Use invented details and an @example.test address.</p>}
    <ol className="account-steps" aria-label="Registration steps">{steps.map((label, index) => <li key={label} aria-current={step === index ? 'step' : undefined}>{index + 1}. {label}</li>)}</ol>
    <form className="account-form" onSubmit={advance} noValidate>
      <h2 ref={heading} tabIndex={-1}>{steps[step]}</h2>
      {step === 0 && <fieldset className="role-options"><legend>Requested account type</legend>
        {roles.map(role => <label key={role}><input type="radio" name="requestedRole" value={role} checked={input.requestedRole === role}
          onChange={() => edit('requestedRole', role)} />{workspaces[role].label}</label>)}
      </fieldset>}
      {step === 1 && <div className="account-fields">
        {field('fullName', 'Full name')}{field('email', 'Institutional email', { type: 'email' })}
        {field('organization', input.requestedRole === 'Coordinator' ? 'Hospital, NGO or research organization' : 'Institution or organization')}
        {field('department', 'Department')}{field('position', input.requestedRole === 'Researcher' ? 'Academic or professional position' : 'Job title')}
        {field('country', 'Country')}
        {input.requestedRole === 'Researcher' && <>{field('orcid', 'ORCID', { optional: true })}{field('interests', 'Research interests', { multiline: true })}</>}
      </div>}
      {step === 2 && <div className="account-fields">
        <p className="full-width">{input.requestedRole === 'Custodian'
          ? 'Custodian applications require an authorized invitation and institutional review.'
          : 'Verify your email and provide an institutional affiliation for review. A coordinator may need sponsorship depending on institutional policy.'}</p>
        {field('affiliation', 'Institutional affiliation', { multiline: true })}
        {input.requestedRole !== 'Researcher' && field('invitation', input.requestedRole === 'Custodian' ? 'Invitation code' : 'Sponsor invitation code', { optional: input.requestedRole !== 'Custodian' })}
        {import.meta.env.DEV && demo && input.requestedRole === 'Custodian' && <p className="full-width">Synthetic invitation: <code>TRE-DEMO-INVITE</code></p>}
      </div>}
      {step === 3 && <>
        <dl className="account-summary">
          <div><dt>Requested account type</dt><dd>{workspaces[input.requestedRole].label}</dd></div>
          <div><dt>Applicant</dt><dd>{input.fullName} · {input.email}</dd></div>
          <div><dt>Institution</dt><dd>{input.organization}, {input.department} · {input.country}</dd></div>
          <div><dt>Position</dt><dd>{input.position}</dd></div>
          <div><dt>Affiliation</dt><dd>{input.affiliation}</dd></div>
          {input.interests && input.requestedRole === 'Researcher' && <div><dt>Research interests</dt><dd>{input.interests}</dd></div>}
          {input.orcid && input.requestedRole === 'Researcher' && <div><dt>ORCID</dt><dd>{input.orcid}</dd></div>}
        </dl>
        <label className="check consent"><input type="checkbox" checked={input.consent} onChange={event => edit('consent', event.target.checked)}
          aria-invalid={!!errors.consent} aria-describedby={errors.consent ? 'consent-error' : undefined} />
          I agree to submit these details for account review and understand that access requires approval.</label>
        {errors.consent && <p id="consent-error" className="field-error">{errors.consent}</p>}
      </>}
      {Object.values(errors).some(Boolean) && <p role="alert" className="field-error">Check the highlighted fields.</p>}
      {failure && <p role="alert" className="field-error">{failure}</p>}
      <div className="actions account-actions">
        {step > 0 ? <button type="button" disabled={saving} onClick={() => { setStep(step - 1); setErrors({}); setFailure('') }}>Back</button> : <Link className="button" to="/sign-in">Back to sign-in</Link>}
        <button className="primary" disabled={saving}>{saving ? 'Working…' : step === 3 ? 'Submit application' : 'Continue'}</button>
      </div>
    </form>
  </AccountLayout>
}

export function ApplicationStatus({ api, demo, onActivate }: { api: AccountApi; demo: boolean; onActivate: () => Promise<void> }) {
  const { applicationId = '' } = useParams()
  const location = useLocation()
  const load = useCallback((signal: AbortSignal) => api.status(applicationId, signal), [api, applicationId])
  const result = useResource(load, applicationId)
  const [code, setCode] = useState('')
  const [feedback, setFeedback] = useState('')
  const [error, setError] = useState<unknown>()
  const [busy, setBusy] = useState(false)
  const navigate = useNavigate()

  async function act(operation: () => Promise<unknown>, message = '', reload = true) {
    setBusy(true); setError(undefined); setFeedback('')
    try {
      await operation()
      setFeedback(message)
      if (reload) result.retry()
    } catch (error) { setError(error) }
    finally { setBusy(false) }
  }

  return <AccountLayout>
    <h1>Account application</h1>
    {result.pending || result.error ? <State loading={result.pending} error={result.error} retry={result.retry} /> : result.data &&
      <><ApplicationSummary application={result.data} />
        {result.data.status === 'PendingEmail' && <>
          <h2><Mail size={16} /> Verification email {import.meta.env.DEV && demo ? '(simulated)' : ''}</h2>
          <p>{import.meta.env.DEV && demo ? 'Demo email prepared. No email was sent.' : location.state?.submitted ? 'The service accepted your application. Check your institutional inbox for the verification message.' : 'Check your institutional inbox for the verification link.'}</p>
          <button disabled={busy} onClick={() => void act(() => api.resend(applicationId), import.meta.env.DEV && demo ? 'Demo resend simulated. No email was sent.' : 'Verification email resend requested.', false)}>Resend verification</button>
          {import.meta.env.DEV && demo && <form className="account-form" onSubmit={event => { event.preventDefault(); void act(() => api.verify(code, applicationId), 'Demo email verified.') }}>
            <label htmlFor="demo-verification-code">Simulated verification code</label>
            <input id="demo-verification-code" value={code} onChange={event => setCode(event.target.value)} required />
            <small>Use <code>TRE-DEMO-VERIFY</code> for the local simulation.</small>
            <button className="primary" disabled={busy}>Verify demo email</button>
          </form>}
        </>}
        {result.data.status === 'PendingInstitutionalReview' && <p>Email verified. Your institution and requested account type are pending review.</p>}
        {result.data.status === 'Rejected' && <p>Contact your institution’s TRE sponsor about the decision before applying again.</p>}
        {result.data.status === 'Suspended' && <p>Contact your institution’s TRE sponsor for help restoring access.</p>}
        {import.meta.env.DEV && demo && result.data.status === 'PendingInstitutionalReview' && api.reviewDemo && <div className="login-demo">
          <strong>Simulated review result</strong><p>Choose an outcome to demonstrate the application states.</p>
          <div className="actions">
            <button disabled={busy} onClick={() => void act(() => api.reviewDemo!(applicationId, 'Approved'))}>Simulate account approval</button>
            <button disabled={busy} onClick={() => void act(() => api.reviewDemo!(applicationId, 'Rejected'))}>Simulate account rejection</button>
          </div>
        </div>}
        {feedback && <p className="success" role="status">{feedback}</p>}
        {error != null && <State error={error} />}
        <div className="actions account-actions">
          <button disabled={busy} onClick={result.retry}>Refresh status</button>
          {result.data.status === 'Approved' && (import.meta.env.DEV && demo && api.activateDemo
            ? <button disabled={busy} className="primary" onClick={() => void act(async () => {
              await api.activateDemo!(applicationId); await onActivate(); navigate('/')
            }, '', false)}>Open approved demo workspace</button>
            : <Link className="button primary" to="/sign-in">Institutional sign-in</Link>)}
        </div>
      </>}
    <p><Link to="/sign-in">Back to sign-in</Link></p>
  </AccountLayout>
}

function ApplicationSummary({ application }: { application: Application }) {
  return <><p className="account-status" role="status"><ShieldCheck size={16} /> {accountLabels[application.status]}</p>
    <dl className="account-summary">
      <div><dt>Requested account type</dt><dd>{workspaces[application.requestedRole]?.label ?? 'Unavailable'}</dd></div>
      <div><dt>Email verification</dt><dd>{application.emailVerified ? 'Verified' : 'Pending'}</dd></div>
      <div><dt>Institutional verification</dt><dd>{application.institutionVerified ? 'Verified' : 'Not confirmed'}</dd></div>
      <div><dt>Assigned platform role</dt><dd>{application.status === 'Approved' && application.assignedRole ? workspaces[application.assignedRole]?.label ?? 'Unavailable' : 'Not assigned'}</dd></div>
      <div><dt>Workspace eligibility</dt><dd>{application.status === 'Approved' && application.assignedRole ? 'Eligible after successful sign-in' : 'Restricted'}</dd></div>
      {application.reason && <div><dt>Review decision</dt><dd>{application.reason}</dd></div>}
    </dl></>
}

export function VerifyEmail({ api }: { api: AccountApi }) {
  const location = useLocation()
  const navigate = useNavigate()
  const [token, setToken] = useState(() => new URLSearchParams(location.search).get('token') ?? '')
  const [application, setApplication] = useState<Application>()
  const [error, setError] = useState<unknown>()
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    if (location.search) navigate('/account/verify', { replace: true })
  }, [location.search, navigate])

  async function submit() {
    if (!token) return
    setBusy(true); setError(undefined); setToken('')
    try { setApplication(await api.verify(token)) }
    catch (error) { setError(error) }
    finally { setBusy(false) }
  }

  return <AccountLayout>
    <h1>Verify institutional email</h1>
    {busy && <State loading />}
    {error != null && <State error={error} />}
    {application ? <><p className="success"><CheckCircle2 size={16} /> Email verified.</p><Link to={'/account/applications/' + encodeURIComponent(application.applicationId)}>View application status</Link></>
      : token ? <><p>Confirm the verification request from your institutional email.</p><button className="primary" onClick={() => void submit()}>Confirm email verification</button></>
        : !busy && !error && <State error={new ApiError(410, 'This verification link is invalid or expired.')} />}
    <p><Link to="/sign-in">Back to sign-in</Link></p>
  </AccountLayout>
}

export function AccountProfile() {
  const { api, user, onError } = useTre()
  const load = useCallback((signal: AbortSignal) => api.accounts.profile(signal), [api])
  const result = useResource(load, user.userId)
  const [draft, setDraft] = useState<ProfileChanges>()
  const [error, setError] = useState<unknown>()
  const [saved, setSaved] = useState(false)
  const [busy, setBusy] = useState(false)
  const returnToEdit = useRef(false)
  const focusDepartment = useCallback((input: HTMLInputElement | null) => input?.focus(), [])
  const focusEdit = useCallback((button: HTMLButtonElement | null) => {
    if (button && returnToEdit.current) {
      returnToEdit.current = false
      button.focus()
    }
  }, [])
  useEffect(() => { if (result.error) onError(result.error) }, [result.error, onError])
  async function save(event: FormEvent) {
    event.preventDefault()
    if (!draft) return
    setBusy(true); setError(undefined); setSaved(false)
    try {
      await api.accounts.updateProfile(draft)
      returnToEdit.current = true
      setSaved(true); setDraft(undefined); result.retry()
    }
    catch (error) { setError(error); onError(error) }
    finally { setBusy(false) }
  }
  const profile = result.data
  return <section className="workspace operations-workspace operations-profile">
    <PageTitle title="Account profile" icon={<UserRound size={20} />} />
    {result.pending || result.error ? <section className="panel profile-panel"><State loading={result.pending} error={result.error} retry={result.retry} /></section> : profile &&
      <div className="operations-profile-layout">
        <section className="panel"><h2>Institutional identity</h2><div className="panel-body">
          <dl className="account-summary">
            <div><dt>Full name</dt><dd>{profile.fullName}</dd></div>
            <div><dt>Institutional email</dt><dd>{profile.email}</dd></div>
            <div><dt>Organization</dt><dd>{profile.organization}</dd></div>
            <div><dt>Assigned platform role</dt><dd>{workspaces[user.role].label}</dd></div>
            <div className="profile-verification"><dt>Verification</dt><dd>Email {profile.emailVerified ? 'verified' : 'unverified'} · Institution {profile.institutionVerified ? 'verified' : 'unverified'}</dd></div>
          </dl>
        </div></section>
        <section className="panel operations-profile-details"><h2>Professional details</h2><div className="panel-body">
          {draft ? <form className="account-form" onSubmit={save}>
            <label>Department<input ref={focusDepartment} value={draft.department} maxLength={200} onChange={event => setDraft({ ...draft, department: event.target.value })} /></label>
            <label>Professional position<input value={draft.position} maxLength={200} onChange={event => setDraft({ ...draft, position: event.target.value })} /></label>
            <div className="actions"><button className="primary" disabled={busy}>Save profile</button><button type="button" disabled={busy} onClick={() => { returnToEdit.current = true; setDraft(undefined) }}>Cancel</button></div>
          </form> : <><dl className="account-summary">
            <div><dt>Department</dt><dd>{profile.department || 'Unavailable'}</dd></div>
            <div><dt>Professional position</dt><dd>{profile.position || 'Unavailable'}</dd></div>
          </dl><div className="actions"><button ref={focusEdit} onClick={() => { setSaved(false); setDraft({ department: profile.department, position: profile.position }) }}>Edit profile</button></div></>}
          {saved && <p role="status" className="success">Profile updated.</p>}
          {error != null && <State error={error} />}
        </div></section>
      </div>}
  </section>
}
