import assert from 'node:assert/strict'
import { test } from 'node:test'
import { aggregate, filterRows, validateChart, validateView } from '../../src/api/analysis.ts'
import type { ChartInput, Field } from '../../src/api/types.ts'

const fields: Field[] = [
  { fieldId: 'age', dataType: 'number', label: 'Age' },
  { fieldId: 'visit', dataType: 'date', label: 'Visit' },
  { fieldId: 'group', dataType: 'category', label: 'Group', allowedValues: ['A', 'B'] },
]
const rows = [
  { age: 21, visit: '2025-01-01', group: 'A' },
  { age: 31, visit: '2025-01-02', group: 'B' },
  { age: 43, visit: '2025-01-02', group: 'B' },
  { age: null, visit: '2025-01-03', group: 'B' },
]
const config: ChartInput = { type: 'Bar', title: '', xField: 'group', aggregation: 'count' }

test('combines inclusive numeric, categorical and ISO date filters and excludes nulls', () => {
  const filtered = filterRows(rows, [{ fieldId: 'age', min: 30, max: 43 }, { fieldId: 'group', value: 'B' }, { fieldId: 'visit', max: '2025-01-02' }])
  assert.deepEqual(filtered.map(row => row.age), [31, 43])
})

test('rejects empty projections, blocked IDs, inverted bounds and unknown category values', () => {
  assert.throws(() => validateView(fields, { selectedColumns: [], filters: [] }), /at least one/)
  assert.throws(() => validateView(fields, { selectedColumns: ['patient_id'], filters: [] }), /unavailable/)
  assert.throws(() => validateView(fields, { selectedColumns: ['age'], filters: [{ fieldId: 'age', min: 50, max: 20 }] }), /minimum/)
  assert.throws(() => validateView(fields, { selectedColumns: ['age'], filters: [{ fieldId: 'group', value: 'C' }] }), /available filter/)
})

test('requires ordered line axes and allowed numeric measures', () => {
  assert.throws(() => validateChart(fields, ['group'], { ...config, type: 'Line' }), /date or numeric/)
  assert.throws(() => validateChart(fields, ['group'], { ...config, aggregation: 'mean', yField: 'age' }), /numeric Y-axis/)
  assert.doesNotThrow(() => validateChart(fields, ['visit', 'group'], { ...config, type: 'Line', xField: 'visit', groupField: 'group' }))
  assert.throws(() => validateChart(fields, ['group', 'age'], { ...config, type: 'Scatter', xField: 'group', yField: 'age' }), /numeric X-axis/)
  assert.throws(() => validateChart(fields, ['age', 'group'], { ...config, type: 'Scatter', xField: 'age', yField: 'group' }), /numeric Y-axis/)
  assert.doesNotThrow(() => validateChart(fields, ['age'], { ...config, type: 'Scatter', xField: 'age', yField: 'age' }))
  assert.doesNotThrow(() => validateChart(fields, ['group'], { ...config, type: 'Pie', xField: 'group' }))
})

test('aggregates all matching records, with counts, scatter pairs and null-aware grouped means', () => {
  const matching = filterRows(rows, [{ fieldId: 'group', value: 'B' }])
  assert.deepEqual(aggregate(matching, 'v', config).series[0].points, [{ x: 'B', y: 3 }])
  const line = aggregate(matching, 'v', { ...config, type: 'Line', xField: 'visit', groupField: 'group', aggregation: 'mean', yField: 'age' })
  assert.equal(line.matchedCount, 3)
  assert.deepEqual(line.series, [{ name: 'B', points: [{ x: '2025-01-02', y: 37 }] }])
  const scatter = aggregate(matching, 'v', { ...config, type: 'Scatter', xField: 'age', yField: 'age' })
  assert.deepEqual(scatter.series, [{ name: 'All records', points: [{ x: '31', y: 31 }, { x: '43', y: 43 }] }])
  const pie = aggregate(rows, 'v', { ...config, type: 'Pie', xField: 'group' })
  assert.deepEqual(pie.series[0].points, [{ x: 'A', y: 1 }, { x: 'B', y: 3 }])
})
