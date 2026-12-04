// Question-by-question prompt for the coordinator (S-05 local terms and TRE-08 answer translations).
// Opens after upload and from the check, local terms and prepare screens whenever questions are still open.
import { useEffect, useRef, useState } from 'react'
import { useTre } from './app'
import type { Intake } from './api/workflows'
import { languageName, languages, openAnswers, readEnglish, type Answer, type AnswerTranslation } from './api/answers'
import { errorMessage } from './ui'

export type Question = { kind: 'answer'; value: string } | { kind: 'term'; term: string }

/** Terms still needing a definition: flagged terms left blank, then detected terms nobody has documented yet. */
export const openTerms = (item: Intake) => [
  ...item.localTerms.filter(row => !row.definition.trim()),
  ...(item.detectedTerms ?? []).filter(term => !item.localTerms.some(row => row.term === term)).map(term => ({ term, definition: '' })),
]

/** Unanswered translations first, then local terms without a definition. `allAnswers` lets the coordinator change answers. */
export function openQuestions(item: Intake, { allAnswers = false, terms = true } = {}): Question[] {
  const answers = allAnswers ? item.answerTranslations ?? [] : openAnswers(item.answerTranslations)
  return [
    ...answers.map(row => ({ kind: 'answer' as const, value: row.value })),
    ...(terms ? openTerms(item).map(row => ({ kind: 'term' as const, term: row.term })) : []),
  ]
}

const answerText: Record<Answer, string> = {
  Yes: 'Yes', No: 'No', Unknown: "Don't know / not answered (leave the cell blank)", Keep: 'Keep it exactly as written',
}
export const answerLabel = (answer?: Answer) => answer === 'Unknown' ? "Don't know (left blank)" : answer === 'Keep' ? 'Kept as written' : answer ?? 'Not answered yet'
const where = (columns: Record<string, number>) => Object.entries(columns).map(([name, total]) => total + '× in ' + name).join('; ')

export function QuestionPrompt({ item, questions, onClose }: { item: Intake; questions: Question[]; onClose: () => void }) {
  const { api, user, onError } = useTre()
  const dialog = useRef<HTMLDialogElement>(null)
  const [current, setCurrent] = useState(item)
  const [index, setIndex] = useState(0)
  const [choice, setChoice] = useState<Answer>()
  const [language, setLanguage] = useState('')
  const [definition, setDefinition] = useState('')
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState<'asking' | 'saving'>()
  const question = questions[index]
  const row = question?.kind === 'answer' ? current.answerTranslations?.find(entry => entry.value === question.value) : undefined
  const last = index === questions.length - 1

  useEffect(() => {
    const element = dialog.current
    if (element && !element.open) element.showModal()
    return () => element?.close()
  }, [])
  // Load each question's starting values: an earlier answer, else the suggestion.
  useEffect(() => {
    setMessage('')
    if (question?.kind === 'answer') {
      const entry = item.answerTranslations?.find(value => value.value === question.value)
      setChoice(entry?.answer ?? entry?.suggestion)
      setLanguage(entry?.language && entry.language !== 'en' ? entry.language : '')
    } else if (question) {
      setDefinition(item.localTerms.find(value => value.term === question.term)?.definition ?? '')
      // A detected term is saved as a new local term the first time it is defined.
    }
  }, [question, item])

  function next() {
    if (last) onClose()
    else setIndex(index + 1)
  }
  function updateRow(change: Partial<AnswerTranslation>) {
    setCurrent(value => ({ ...value, answerTranslations: value.answerTranslations?.map(entry => entry.value === row?.value ? { ...entry, ...change } : entry) }))
  }

  async function ask() {
    if (!row || !api.workflows.translateAnswer) return
    if (!language) { setMessage('Choose the language first, so the translator knows what to translate from.'); return }
    setBusy('asking'); setMessage('Asking the online translator…')
    try {
      const text = await api.workflows.translateAnswer(current.datasetId, row.value, language)
      const suggestion = readEnglish(text)
      updateRow({ onlineText: text, language, ...(suggestion ? { suggestion, suggestedBy: 'online translator' as const } : {}) })
      if (suggestion) setChoice(suggestion)
      setMessage('')
    } catch (error) { setMessage(errorMessage(error) + ' Choose the answer yourself.') }
    finally { setBusy(undefined) }
  }

  async function save() {
    if (!question) return
    setBusy('saving'); setMessage('')
    try {
      if (question.kind === 'answer' && row && api.workflows.saveAnswers) {
        if (!choice) { setMessage('Choose one of the answers, or press Skip.'); return }
        const confirmed = choice === row.suggestion && row.suggestedBy ? row.suggestedBy + ', confirmed by ' + user.displayName : user.displayName
        const rows = (current.answerTranslations ?? []).map(entry => entry.value === row.value
          ? { ...entry, language: language || entry.language, answer: choice, decidedBy: confirmed } : entry)
        setCurrent(await api.workflows.saveAnswers(current.datasetId, rows))
      } else if (question.kind === 'term') {
        if (!definition.trim()) { setMessage('Type a definition, or press Skip.'); return }
        setCurrent(await api.workflows.saveTerm(current.datasetId, question.term, definition.trim()))
      }
      next()
    } catch (error) { setMessage(errorMessage(error)); onError(error) }
    finally { setBusy(undefined) }
  }

  if (!question) return null
  const term = question.kind === 'term' ? { term: question.term } : undefined
  return <dialog ref={dialog} className="question-prompt" aria-labelledby="question-title" onCancel={event => { event.preventDefault(); onClose() }}>
    <p className="question-progress">Question {index + 1} of {questions.length} · {question.kind === 'answer' ? 'translation' : 'local term'}</p>
    {question.kind === 'answer' && row ? <>
      <h2 id="question-title">What does “{row.value}” mean?</h2>
      <p className="hint">Found {where(row.columns)}. These are yes/no columns.</p>
      <label>Language of this answer<select value={language} onChange={event => setLanguage(event.target.value)}>
        <option value="">Not sure</option>{languages.map(([code, name]) => <option key={code} value={code}>{name}</option>)}
      </select></label>
      <p className={row.suggestion ? 'scope-note' : 'scope-note attention'} role="status">{row.onlineText !== undefined
        ? <>Online translator says: “{row.onlineText}”{row.suggestedBy === 'online translator' ? ' → suggested answer: ' + row.suggestion : '. That is not a clear yes or no, so please choose.'}</>
        : row.suggestion ? 'Suggested: ' + answerLabel(row.suggestion) + ', from the ' + row.suggestedBy + '. Check it and save.'
          : 'This word is not in the built-in dictionary. Choose the answer yourself' + (api.workflows.translateAnswer ? ', or ask the online translator.' : '.')}</p>
      <fieldset className="answer-choices"><legend>Answer in English</legend>
        {(Object.keys(answerText) as Answer[]).map(value => <label key={value} className="answer-choice">
          <input type="radio" name="answer" value={value} checked={choice === value} onChange={() => setChoice(value)} /> {answerText[value]}
        </label>)}
      </fieldset>
      {api.workflows.translateAnswer && <>
        <div className="actions"><button type="button" disabled={!!busy} onClick={() => void ask()}>Ask the online translator</button></div>
        <p className="hint">The translator receives only the word “{row.value}” and its language. No names, IDs or other cells are sent.</p>
      </>}
    </> : <>
      <h2 id="question-title">What does “{term?.term}” mean at your site?</h2>
      <p className="hint">Researchers in other countries may misread this term. A short plain-English definition is enough.
        Definitions are required before preparation, but you can skip for now and come back.</p>
      <label>Definition<textarea value={definition} onChange={event => setDefinition(event.target.value)} /></label>
    </>}
    {message && <p className={busy === 'asking' ? 'hint' : 'field-error'} role={busy === 'asking' ? 'status' : 'alert'}>{message}</p>}
    <div className="actions question-actions">
      <button type="button" disabled={busy === 'saving'} onClick={onClose}>Finish later</button>
      <span className="spacer" />
      <button type="button" disabled={!!busy} onClick={next}>Skip</button>
      <button type="button" className="primary" disabled={!!busy} onClick={() => void save()}>{busy === 'saving' ? 'Saving…' : last ? 'Save and finish' : 'Save and next'}</button>
    </div>
  </dialog>
}

/** Table of every translated answer, for the check and local terms screens. */
export function AnswerTranslations({ item, onReview }: { item: Intake; onReview?: () => void }) {
  const rows = item.answerTranslations ?? []
  const waiting = openAnswers(rows).length
  return <section className="panel answer-translations"><h2>Translations of yes/no answers</h2><div className="panel-body">
    {!rows.length ? <p>All yes/no answers are already in English.</p> : <div className="table-scroll"><table className="list-table">
      <thead><tr><th>Written answer</th><th>Found</th><th>Language</th><th>In English</th><th>Decided by</th></tr></thead>
      <tbody>{rows.map(row => <tr key={row.value}><td><strong>{row.value}</strong></td><td>{where(row.columns)}</td>
        <td>{languageName(row.language)}</td><td>{answerLabel(row.answer)}</td>
        <td>{row.decidedBy ?? (row.suggestion ? 'Suggested: ' + row.suggestion + ' (' + row.suggestedBy + ')' : '—')}</td></tr>)}</tbody>
    </table></div>}
    {rows.length > 0 && onReview && item.status === 'Checked' && <div className="actions">
      <button className={waiting ? 'primary' : undefined} onClick={onReview}>{waiting ? 'Answer ' + waiting + ' translation question(s)' : 'Change answers'}</button>
    </div>}
  </div></section>
}
