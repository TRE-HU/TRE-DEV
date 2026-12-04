import { ApiError, type Chart, type ChartInput, type Field, type Filter, type Row, type ViewInput } from './types.ts'

export function validateView(fields: Field[], input: ViewInput) {
  const definitions = new Map(fields.map(field => [field.fieldId, field]))
  if (!input.selectedColumns.length) throw new ApiError(422, 'Select at least one column.')
  if (input.selectedColumns.some(id => !definitions.has(id))) throw new ApiError(422, 'A selected column is unavailable.')
  for (const { fieldId, min, max, value } of input.filters) {
    const field = definitions.get(fieldId)
    if (!field) throw new ApiError(422, 'A filter column is unavailable.')
    if (field.dataType === 'number' && [min, max].some(bound => bound !== undefined && (typeof bound !== 'number' || !Number.isFinite(bound)))) {
      throw new ApiError(422, 'Enter valid numeric filter values.')
    }
    if (min !== undefined && max !== undefined && min > max) throw new ApiError(422, 'The minimum must be at or below the maximum.')
    if (value !== undefined && field.allowedValues && !field.allowedValues.includes(value)) {
      throw new ApiError(422, 'Choose an available filter value.')
    }
  }
}

export function filterRows(rows: Row[], filters: Filter[]) {
  return rows.filter(row => filters.every(({ fieldId, min, max, value }) => {
    const cell = row[fieldId]
    if (cell === null || cell === undefined) return false
    if (value !== undefined) return String(cell) === value
    return (min === undefined || cell >= min) && (max === undefined || cell <= max)
  }))
}

export function validateChart(fields: Field[], selected: string[], input: ChartInput) {
  const allowed = fields.filter(field => selected.includes(field.fieldId))
  const x = allowed.find(field => field.fieldId === input.xField)
  if (!x) throw new ApiError(422, 'Choose an X-axis column.')
  if (input.type === 'Line' && !['date', 'number'].includes(x.dataType)) {
    throw new ApiError(422, 'A line chart needs a date or numeric X-axis.')
  }
  if (input.type === 'Scatter') {
    if (x.dataType !== 'number') throw new ApiError(422, 'A scatter plot needs a numeric X-axis.')
    if (!allowed.some(field => field.fieldId === input.yField && field.dataType === 'number')) {
      throw new ApiError(422, 'Choose a numeric Y-axis for a scatter plot.')
    }
  } else if (input.aggregation !== 'count' && !allowed.some(field => field.fieldId === input.yField && field.dataType === 'number')) {
    throw new ApiError(422, 'Choose a numeric Y-axis for this aggregation.')
  }
  if (input.groupField && !allowed.some(field => field.fieldId === input.groupField && ['category', 'boolean'].includes(field.dataType))) {
    throw new ApiError(422, 'Choose an available grouping column.')
  }
}

export function aggregate(rows: Row[], viewId: string, input: ChartInput): Chart {
  if (input.type === 'Scatter') {
    const groups = new Map<string, { x: string; y: number }[]>()
    for (const row of rows) {
      const x = row[input.xField]
      const y = input.yField ? row[input.yField] : null
      if (typeof x !== 'number' || !Number.isFinite(x) || typeof y !== 'number' || !Number.isFinite(y)) continue
      const group = input.groupField ? String(row[input.groupField] ?? 'Missing') : 'All records'
      const list = groups.get(group) ?? []
      list.push({ x: String(x), y })
      groups.set(group, list)
    }
    const series = Array.from(groups, ([name, points]) => ({
      name,
      points: points.sort((a, b) => Number(a.x) - Number(b.x)),
    }))
    return { viewId, matchedCount: rows.length, series }
  }
  const groups = new Map<string, Map<string, { total: number; count: number }>>()
  for (const row of rows) {
    const x = row[input.xField]
    const y = input.yField ? row[input.yField] : null
    if (x == null || (input.aggregation !== 'count' && typeof y !== 'number')) continue
    const group = input.groupField ? String(row[input.groupField] ?? 'Missing') : 'All records'
    const buckets = groups.get(group) ?? new Map()
    const bucket = buckets.get(String(x)) ?? { total: 0, count: 0 }
    bucket.count += 1
    bucket.total += typeof y === 'number' ? y : 0
    buckets.set(String(x), bucket)
    groups.set(group, buckets)
  }
  const series = Array.from(groups, ([name, buckets]) => ({
    name,
    points: Array.from(buckets, ([x, { total, count }]) => ({
      x, y: input.aggregation === 'count' ? count : input.aggregation === 'sum' ? total : total / count,
    })).sort((a, b) => a.x.localeCompare(b.x, 'en', { numeric: true })),
  }))
  return { viewId, matchedCount: rows.length, series }
}
