import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { ArrowRight, BarChart3, ChartLine, Play, SlidersHorizontal } from 'lucide-react'
import { useTre } from './app'
import { validateChart } from './api/analysis'
import { ApiError, type Chart, type ChartInput, type Field, type View } from './api/types'
import { State, errorMessage, useResource } from './ui'

export function ChartWorkspace({ view, fields, onScopeFailure, onChartFields }: {
  view?: View; fields: Field[]; onScopeFailure: (viewId: string, error: ApiError) => void
  onChartFields: (fields?: Pick<ChartInput, 'xField' | 'yField' | 'groupField'>) => void
}) {
  const { api, onError } = useTre()
  const [input, setInput] = useState<ChartInput>({ type: 'Bar', title: '', xField: '', aggregation: 'count' })
  const [selected, setSelected] = useState(false)
  const [submitted, setSubmitted] = useState<ChartInput>()
  const [revision, setRevision] = useState(0)
  const [failure, setFailure] = useState('')
  const load = useCallback(async (signal: AbortSignal) => {
    if (!view || !submitted) return
    validateChart(fields, view.selectedColumns, submitted)
    return api.chart(view, submitted, signal)
  }, [api, fields, submitted, view])
  const plot = useResource(load, (view?.viewId ?? '') + ':' + (submitted ? revision : 'draft'))
  const busy = !!submitted && (!view || !!plot.pending)
  const chartable = fields.filter(field => field.chartable !== false)
  const yFields = chartable.filter(field => field.dataType === 'number')
  const xFields = input.type === 'Line' ? chartable.filter(field => ['date', 'number'].includes(field.dataType)) : chartable
  const groups = api.capabilities?.chartGrouping === false ? [] : chartable.filter(field => ['category', 'boolean'].includes(field.dataType))

  useEffect(() => {
    onChartFields(plot.data && submitted ? {
      xField: submitted.xField, yField: submitted.aggregation === 'count' ? undefined : submitted.yField, groupField: submitted.groupField,
    } : undefined)
  }, [onChartFields, plot.data, submitted])

  useEffect(() => {
    if (!plot.error) return
    onError(plot.error)
    if (view && plot.error instanceof ApiError && [403, 404, 409].includes(plot.error.status)) onScopeFailure(view.viewId, plot.error)
  }, [onError, onScopeFailure, plot.error, view])

  function edit(changes: Partial<ChartInput>) {
    setInput(previous => ({ ...previous, ...changes }))
    setSubmitted(undefined)
    setFailure('')
  }

  function choose(type: ChartInput['type']) {
    edit({ type, xField: '' })
    setSelected(true)
  }

  function draw(event: FormEvent) {
    event.preventDefault()
    if (!view) return
    setFailure('')
    try { validateChart(fields, view.selectedColumns, input) }
    catch (error) { setSubmitted(undefined); setFailure(errorMessage(error)); return }
    setSubmitted(input)
    setRevision(previous => previous + 1)
  }

  return <section className="panel chart-panel">
    <h2><BarChart3 size={16} /> {selected ? input.type + ' chart configuration' : 'Choose a chart'} {view && <code>{view.viewId}</code>}</h2>
    {!selected ? <div className="chart-picker">
      <button onClick={() => choose('Bar')}><strong>Bar chart</strong><i><BarChart3 size={21} /></i><span>Compare counts or measures across categories.</span><ArrowRight className="chart-arrow" size={16} /></button>
      <button onClick={() => choose('Line')}><strong>Line chart</strong><i><ChartLine size={21} /></i><span>Show changes across dates or ordered numeric values.</span><ArrowRight className="chart-arrow" size={16} /></button>
    </div> : <>
      <form className="chart-form" onSubmit={draw}>
        <label>Chart title<input value={input.title} onChange={event => edit({ title: event.target.value })} placeholder={input.type + ' chart'} /></label>
        <label>X-axis<select value={xFields.some(field => field.fieldId === input.xField) ? input.xField : ''} onChange={event => edit({ xField: event.target.value })}>
          <option value="">Choose a column</option>{xFields.map(field => <option value={field.fieldId} key={field.fieldId}>{field.label}</option>)}
        </select></label>
        <label>Aggregation<select value={input.aggregation} onChange={event => edit({ aggregation: event.target.value as ChartInput['aggregation'] })}>
          <option value="count">Count of rows</option><option value="sum">Sum</option><option value="mean">Mean</option>
        </select></label>
        {input.aggregation !== 'count' && <label>Y-axis<select value={yFields.some(field => field.fieldId === input.yField) ? input.yField : ''} onChange={event => edit({ yField: event.target.value })}>
          <option value="">Choose a numeric column</option>{yFields.map(field => <option value={field.fieldId} key={field.fieldId}>{field.label}</option>)}
        </select></label>}
        {(groups.length > 0 || input.groupField) && <label>Group by<select value={groups.some(field => field.fieldId === input.groupField) ? input.groupField : ''} onChange={event => edit({ groupField: event.target.value || undefined })}>
          <option value="">None</option>{groups.map(field => <option value={field.fieldId} key={field.fieldId}>{field.label}</option>)}
        </select></label>}
        <div className="actions"><button className="primary" disabled={busy || !view}><Play size={14} /> Generate chart</button><button type="button" onClick={() => {
          setSelected(false); setSubmitted(undefined); setFailure('')
        }}>Change chart type</button></div>
      </form>
      {failure && <p className="field-error control-error" role="alert">{failure}</p>}
      {!failure && !busy && plot.error != null && <State error={plot.error} retry={plot.error instanceof ApiError && plot.error.status === 422 ? undefined : plot.retry} />}
      {busy && <State loading />}
      {!busy && plot.data && submitted && <Plot chart={plot.data} input={submitted} fields={fields} />}
      {!busy && !submitted && !failure && <div className="chart-placeholder"><SlidersHorizontal size={23} /><p>Choose an axis and generate the chart to preview the filtered data.</p></div>}
    </>}
  </section>
}

const colors = ['#196583', '#937235', '#8171a5', '#4e8165', '#b65e50', '#356f6c']
const numberFormat = new Intl.NumberFormat('en', { maximumFractionDigits: 2 })

function Plot({ chart, input, fields }: { chart: Chart; input: ChartInput; fields: Field[] }) {
  const title = input.title.trim() || input.type + ' chart'
  if (!chart.series.length) return <State>No chartable values in this filtered view.</State>
  const xField = fields.find(field => field.fieldId === input.xField)
  const yField = fields.find(field => field.fieldId === input.yField)
  const parseX = xField?.dataType === 'date' ? (value: string) => Date.parse(value) : Number
  const valueOrder = new Map(xField?.allowedValues?.map((value, index) => [value, index]))
  const keys = [...new Set(chart.series.flatMap(series => series.points.map(point => point.x)))]
    .sort((a, b) => input.type === 'Line' ? parseX(a) - parseX(b)
      : (valueOrder.get(a) ?? Infinity) - (valueOrder.get(b) ?? Infinity) || a.localeCompare(b, 'en', { numeric: true }))
  const points = chart.series.flatMap(series => series.points)
  const high = points.reduce((maximum, point) => Math.max(maximum, point.y), 1)
  const min = points.reduce((minimum, point) => Math.min(minimum, point.y), 0)
  const step = input.aggregation === 'count' ? Math.ceil(high / 4) : (high - min) / 4
  const max = min + step * 4
  const left = 54, right = 585, top = 17, bottom = 220
  const y = (value: number) => bottom - (value - min) / (max - min) * (bottom - top)
  const band = (right - left) / keys.length
  const first = parseX(keys[0]), last = parseX(keys[keys.length - 1])
  const x = (key: string) => input.type === 'Bar' ? left + (keys.indexOf(key) + .5) * band
    : first === last ? (left + right) / 2 : left + (parseX(key) - first) / (last - first) * (right - left)
  const bar = Math.min(42, band * .72 / chart.series.length)
  const ticks = Array.from({ length: 5 }, (_, i) => min + i * step)
  const shown: string[] = []
  for (const key of keys) {
    const previous = shown.at(-1)
    if (previous === undefined || x(key) - x(previous) >= 80) shown.push(key)
  }
  const yLabel = input.aggregation === 'count' ? 'Count' : (input.aggregation === 'sum' ? 'Sum' : 'Mean') + ' of ' + (yField?.label ?? '')
  function pointLabel(series: string, point: { x: string; y: number }) {
    return [input.groupField && series, (xField?.label ?? 'X-axis') + ': ' + point.x, yLabel + ': ' + numberFormat.format(point.y)].filter(Boolean).join(' · ')
  }
  return <figure className="plot">
    <figcaption><strong>{title}</strong><span>{chart.matchedCount} matching records · {chart.viewId}</span></figcaption>
    {input.groupField && <ul className="legend" aria-label="Chart legend">{chart.series.map((series, index) => <li key={series.name}><i style={{ background: colors[index % colors.length] }} />{series.name}</li>)}</ul>}
    <div className="plot-axis">{yLabel}</div>
    <svg viewBox="0 0 626 262" role="img" aria-label={title + ', ' + yLabel + ' by ' + (xField?.label ?? '')}>
      {ticks.map(tick => <g key={tick}><line x1={left} x2={right} y1={y(tick)} y2={y(tick)} stroke="#dce3e7" />
        <text x={left - 8} y={y(tick) + 4} textAnchor="end">{numberFormat.format(tick)}</text></g>)}
      <line x1={left} x2={right} y1={y(0)} y2={y(0)} stroke="#7b8a92" />
      <line x1={left} x2={left} y1={top} y2={bottom} stroke="#a9b6bc" />
      {shown.map(key => <text key={key} x={x(key)} y={bottom + 16} textAnchor="middle">{key.length > 13 ? key.slice(0, 11) + '…' : key}</text>)}
      {chart.series.map((series, i) => {
        const color = colors[i % colors.length]
        if (input.type === 'Bar') return <g key={series.name}>{series.points.map(point =>
          <rect key={point.x} x={x(point.x) + (i - chart.series.length / 2) * bar} y={Math.min(y(0), y(point.y))}
            width={bar} height={Math.abs(y(point.y) - y(0))} fill={color}><title>{pointLabel(series.name, point)}</title></rect>)}</g>
        const ordered = [...series.points].sort((a, b) => parseX(a.x) - parseX(b.x))
        return <g key={series.name}><polyline points={ordered.map(point => x(point.x) + ',' + y(point.y)).join(' ')} fill="none" stroke={color} strokeWidth="2.5" />
          {ordered.map(point => <circle key={point.x} cx={x(point.x)} cy={y(point.y)} r={4} fill={color}><title>{pointLabel(series.name, point)}</title></circle>)}</g>
      })}
      <text x={(right + left) / 2} y={253} textAnchor="middle">{xField?.label}</text>
    </svg>
    <details><summary>Chart values</summary><table className="list-table chart-values" aria-label="Chart values"><thead><tr><th>Series</th><th>{xField?.label}</th><th>{yLabel}</th></tr></thead>
      <tbody>{chart.series.flatMap(series => series.points.map(point => <tr key={JSON.stringify([series.name, point.x])}>
        <td>{series.name}</td><td>{point.x}</td><td>{numberFormat.format(point.y)}</td>
      </tr>))}</tbody></table></details>
  </figure>
}
